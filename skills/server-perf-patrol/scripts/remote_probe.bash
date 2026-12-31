# Read-only Linux host telemetry probe (streamed over SSH stdin by patrol.mjs; never installed on host).
# Expects header variables: SAMPLE_SEC, HOURS, TAIL_LINES, SLOW_MS,
# CONFIG_WATCH_FILES, CONFIG_ACCESS_LOGS, DEFAULT_ACCESS_LOGS, SYSTEMD_UNITS.

set -u
export LC_ALL=C
export S_TIME_FORMAT=ISO

DOCKER_OK=0
DOCKER_DENIED=0
if command -v docker >/dev/null 2>&1; then
  if docker info >/dev/null 2>&1; then
    DOCKER_OK=1
  else
    DOCKER_DENIED=1
  fi
fi

read_cgroup_cpu() {
  [ "$DOCKER_OK" -ne 1 ] && return
  local cid path val
  for cid in $(docker ps -q --no-trunc 2>/dev/null); do
    val=""
    for path in \
      "/sys/fs/cgroup/system.slice/docker-${cid}.scope/cpu.stat" \
      "/sys/fs/cgroup/docker/${cid}/cpu.stat" \
      "/sys/fs/cgroup/docker-${cid}.scope/cpu.stat"; do
      if [ -r "$path" ]; then
        val=$(awk '$1=="usage_usec"{print $2; exit}' "$path" 2>/dev/null)
        break
      fi
    done
    if [ -z "$val" ]; then
      for path in \
        "/sys/fs/cgroup/cpu,cpuacct/docker/${cid}/cpuacct.usage" \
        "/sys/fs/cgroup/cpuacct/docker/${cid}/cpuacct.usage" \
        "/sys/fs/cgroup/cpu,cpuacct/system.slice/docker-${cid}.scope/cpuacct.usage" \
        "/sys/fs/cgroup/cpuacct/system.slice/docker-${cid}.scope/cpuacct.usage"; do
        if [ -r "$path" ]; then
          val=$(awk '{printf "%.0f", $1/1000}' "$path" 2>/dev/null)
          break
        fi
      done
    fi
    if [ -n "$val" ]; then
      printf '%s\t%s\n' "$cid" "$val"
    fi
  done
}

now_us() {
  local ns
  ns=$(date +%s%N 2>/dev/null || true)
  if [[ "$ns" =~ ^[0-9]{15,}$ ]]; then
    echo "$((ns / 1000))"
  else
    echo "$(($(date +%s) * 1000000))"
  fi
}

echo "===SPP:META==="
printf 'hostname\t%s\n' "$(hostname 2>/dev/null || uname -n)"
printf 'uname\t%s\n' "$(uname -srm 2>/dev/null || true)"
printf 'cpuCores\t%s\n' "$(nproc 2>/dev/null || getconf _NPROCESSORS_ONLN 2>/dev/null || echo 1)"
printf 'nowUtc\t%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
printf 'nowEpoch\t%s\n' "$(date +%s)"
printf 'tzOffset\t%s\n' "$(date +%z)"
printf 'uptime\t%s\n' "$(cat /proc/uptime 2>/dev/null || echo '0 0')"
printf 'loadavg\t%s\n' "$(cat /proc/loadavg 2>/dev/null || echo '0 0 0 0/0 0')"

echo "===SPP:MEM==="
free -b 2>/dev/null || echo "UNAVAILABLE"

echo "===SPP:DF_BYTES==="
df -B1 -P -T 2>/dev/null || echo "UNAVAILABLE"

echo "===SPP:DF_INODES==="
df -i -P -T 2>/dev/null || echo "UNAVAILABLE"

emit_sar() {
  local flag="$1"
  if ! command -v sar >/dev/null 2>&1; then
    echo "UNAVAILABLE"
    return
  fi
  local days_back=$(( (HOURS + 23) / 24 ))
  [ "$days_back" -lt 1 ] && days_back=1
  [ "$days_back" -gt 7 ] && days_back=7
  local found_sar=0 sdir offset d_dd d_ymd d_compact f
  for sdir in /var/log/sysstat /var/log/sa; do
    [ -d "$sdir" ] || continue
    for (( offset=days_back; offset>=0; offset-- )); do
      if [ "$offset" -eq 0 ]; then
        d_dd=$(date +%d)
        d_ymd=$(date +%Y-%m-%d)
        d_compact=$(date +%Y%m%d)
      else
        d_dd=$(date -d "$offset days ago" +%d 2>/dev/null || true)
        d_ymd=$(date -d "$offset days ago" +%Y-%m-%d 2>/dev/null || true)
        d_compact=$(date -d "$offset days ago" +%Y%m%d 2>/dev/null || true)
      fi
      [ -z "$d_dd" ] && continue
      f=""
      if [ -n "$d_compact" ] && [ -r "$sdir/sa$d_compact" ]; then
        f="$sdir/sa$d_compact"
      elif [ -r "$sdir/sa$d_dd" ]; then
        f="$sdir/sa$d_dd"
      fi
      if [ -n "$f" ]; then
        printf 'SAR_FALLBACK_DATE\t%s\n' "$d_ymd"
        sar "$flag" -f "$f" 2>/dev/null || true
        found_sar=1
      fi
    done
    [ "$found_sar" -eq 1 ] && break
  done
  if [ "$found_sar" -eq 0 ]; then
    printf 'SAR_FALLBACK_DATE\t%s\n' "$(date +%Y-%m-%d)"
    sar "$flag" 2>/dev/null || echo "UNAVAILABLE"
  fi
}

echo "===SPP:SAR_U==="
emit_sar -u

echo "===SPP:SAR_Q==="
emit_sar -q

echo "===SPP:SAMPLE_1==="
printf 'TS_US\t%s\n' "$(now_us)"
printf 'PROC_STAT\t%s\n' "$(head -n 1 /proc/stat 2>/dev/null || true)"
read_cgroup_cpu

sleep "$SAMPLE_SEC"

echo "===SPP:SAMPLE_2==="
printf 'TS_US\t%s\n' "$(now_us)"
printf 'PROC_STAT\t%s\n' "$(head -n 1 /proc/stat 2>/dev/null || true)"
read_cgroup_cpu

echo "===SPP:TOP_PROCS==="
ps -eo pid,pcpu,pmem,rss,comm --sort=-pcpu 2>/dev/null | head -n 11 || echo "UNAVAILABLE"

echo "===SPP:DOCKER_INSPECT==="
if [ "$DOCKER_OK" -eq 1 ]; then
  ALL_CIDS=$(docker ps -a -q --no-trunc 2>/dev/null || true)
  if [ -n "$ALL_CIDS" ]; then
    docker inspect --format '{{.Id}}	{{.Name}}	{{.Config.Image}}	{{.State.Status}}	{{.State.ExitCode}}	{{.State.OOMKilled}}	{{.State.StartedAt}}	{{.State.FinishedAt}}	{{if .State.Health}}{{json .State.Health}}{{else}}null{{end}}' $ALL_CIDS 2>/dev/null || true
  fi
elif [ "$DOCKER_DENIED" -eq 1 ]; then
  echo "DOCKER_DENIED"
else
  echo "UNAVAILABLE"
fi

echo "===SPP:DOCKER_STATS==="
if [ "$DOCKER_OK" -eq 1 ]; then
  docker stats --no-stream --no-trunc --format '{{.ID}}	{{.Name}}	{{.CPUPerc}}	{{.MemUsage}}	{{.MemPerc}}' 2>/dev/null || true
elif [ "$DOCKER_DENIED" -eq 1 ]; then
  echo "DOCKER_DENIED"
else
  echo "UNAVAILABLE"
fi

echo "===SPP:DOCKER_MEM_ANATOMY==="
if [ "$DOCKER_OK" -eq 1 ]; then
  while IFS=$'\t' read -r cid mem_limit_cfg <&3; do
    [ -z "$cid" ] && continue
    anon="" ; slab="" ; file_b="" ; inact_file="" ; peak_b=""
    for cgdir in \
      "/sys/fs/cgroup/system.slice/docker-${cid}.scope" \
      "/sys/fs/cgroup/docker/${cid}" \
      "/sys/fs/cgroup/docker-${cid}.scope"; do
      if [ -r "$cgdir/memory.stat" ]; then
        IFS=$'\t' read -r anon slab file_b inact_file < <(
          awk '$1=="anon"{a=$2} $1=="slab"{s=$2} $1=="file"{f=$2} $1=="inactive_file"{i=$2} END{printf "%s\t%s\t%s\t%s\n", a, s, f, i}' "$cgdir/memory.stat" 2>/dev/null
        )
        [ -r "$cgdir/memory.peak" ] && peak_b=$(cat "$cgdir/memory.peak" 2>/dev/null || true)
        break
      fi
    done
    printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$cid" "${mem_limit_cfg:-0}" "${anon:-}" "${slab:-}" "${file_b:-}" "${inact_file:-}" "${peak_b:-}"
  done 3< <(
    RUNNING_CIDS=$(docker ps -q --no-trunc 2>/dev/null || true)
    if [ -n "$RUNNING_CIDS" ]; then
      docker inspect --format '{{.Id}}	{{.HostConfig.Memory}}' $RUNNING_CIDS 2>/dev/null || true
    fi
  )
elif [ "$DOCKER_DENIED" -eq 1 ]; then
  echo "DOCKER_DENIED"
else
  echo "UNAVAILABLE"
fi

echo "===SPP:POSTGRES==="
if [ "$DOCKER_OK" -eq 1 ]; then
  while IFS=$'\t' read -r cid cname cimg <&3; do
    [ -z "$cid" ] && continue
    # Detect actual PostgreSQL server containers (must contain both postgres server binary and psql)
    if docker exec "$cid" sh -c 'command -v postgres >/dev/null 2>&1 && command -v psql >/dev/null 2>&1' </dev/null 2>/dev/null; then
      pg_user=$(docker inspect --format '{{range .Config.Env}}{{println .}}{{end}}' "$cid" 2>/dev/null | awk -F= '$1=="POSTGRES_USER"{print $2; exit}')
      pg_db=$(docker inspect --format '{{range .Config.Env}}{{println .}}{{end}}' "$cid" 2>/dev/null | awk -F= '$1=="POSTGRES_DB"{print $2; exit}')
      [ -z "$pg_user" ] && pg_user="postgres"
      [ -z "$pg_db" ] && pg_db="$pg_user"
      # List non-template databases: always include configured pg_db plus any other DB >= 20 MiB (up to 3 total)
      db_list=$(docker exec -i "$cid" psql -q -U "$pg_user" -d "$pg_db" -v ON_ERROR_STOP=1 -At <<'DBSQLEOF' 2>/dev/null
SET statement_timeout = '3000ms';
SELECT datname FROM (
  SELECT datname, pg_database_size(datname) AS sz, (datname = current_database()) AS is_cur
  FROM pg_database
  WHERE datistemplate = false
) t
WHERE is_cur OR sz >= 20971520
ORDER BY is_cur DESC, sz DESC
LIMIT 3;
DBSQLEOF
)
      if [ $? -ne 0 ] || [ -z "$db_list" ]; then
        printf 'PG_ERR\t%s\tquery_failed\n' "$cname"
        continue
      fi
      while IFS= read -r target_db <&4; do
        [ -z "$target_db" ] && continue
        pg_out=$(docker exec -i "$cid" psql -q -U "$pg_user" -d "$target_db" -v ON_ERROR_STOP=1 -At -F $'\t' <<'SQLEOF' 2>/dev/null
SET statement_timeout = '3000ms';
SELECT 'DB', current_database(), pg_database_size(current_database()), (SELECT count(*) FROM pg_stat_activity WHERE state = 'active'), (SELECT setting::int FROM pg_settings WHERE name = 'max_connections'), (SELECT coalesce(max(extract(epoch from (now() - query_start))::int), 0) FROM pg_stat_activity WHERE state = 'active' AND pid <> pg_backend_pid());
SELECT 'TBL', current_database(), schemaname || '.' || relname, pg_total_relation_size(relid), coalesce(n_live_tup,0), coalesce(n_dead_tup,0), coalesce(n_tup_ins,0), coalesce(n_tup_upd,0) FROM pg_stat_user_tables ORDER BY pg_total_relation_size(relid) DESC LIMIT 5;
SQLEOF
)
        if [ $? -eq 0 ] && [ -n "$pg_out" ]; then
          printf '%s\n' "$pg_out" | awk -v c="$cname" 'BEGIN{FS=OFS="\t"} ($1=="DB"||$1=="TBL"){ $1=$1 OFS c; print }'
        else
          printf 'PG_ERR\t%s\tquery_failed:%s\n' "$cname" "$target_db"
        fi
      done 4< <(printf '%s\n' "$db_list")
    fi
  done 3< <(docker ps --no-trunc --format '{{.ID}}	{{.Names}}	{{.Image}}' 2>/dev/null)
elif [ "$DOCKER_DENIED" -eq 1 ]; then
  echo "DOCKER_DENIED"
else
  echo "UNAVAILABLE"
fi

echo "===SPP:REDIS==="
if [ "$DOCKER_OK" -eq 1 ]; then
  while IFS=$'\t' read -r cid cname cimg <&3; do
    [ -z "$cid" ] && continue
    if echo "$cimg $cname" | grep -qiE 'redis|valkey'; then
      if docker exec "$cid" sh -c 'command -v redis-cli >/dev/null 2>&1' </dev/null 2>/dev/null; then
        info=$(docker exec "$cid" redis-cli INFO memory clients stats </dev/null 2>&1 | tr -d '\r' || true)
        if echo "$info" | grep -q "NOAUTH"; then
          printf 'REDIS_AUTH\t%s\n' "$cname"
        else
          um=$(printf '%s\n' "$info" | awk -F: '$1=="used_memory"{print $2; exit}')
          up=$(printf '%s\n' "$info" | awk -F: '$1=="used_memory_peak"{print $2; exit}')
          mm=$(printf '%s\n' "$info" | awk -F: '$1=="maxmemory"{print $2; exit}')
          ek=$(printf '%s\n' "$info" | awk -F: '$1=="evicted_keys"{print $2; exit}')
          cc=$(printf '%s\n' "$info" | awk -F: '$1=="connected_clients"{print $2; exit}')
          if [ -n "$um" ]; then
            printf 'REDIS\t%s\t%s\t%s\t%s\t%s\t%s\n' "$cname" "$um" "${up:-0}" "${mm:-0}" "${ek:-0}" "${cc:-0}"
          else
            printf 'REDIS_ERR\t%s\n' "$cname"
          fi
        fi
      fi
    fi
  done 3< <(docker ps --no-trunc --format '{{.ID}}	{{.Names}}	{{.Image}}' 2>/dev/null)
elif [ "$DOCKER_DENIED" -eq 1 ]; then
  echo "DOCKER_DENIED"
else
  echo "UNAVAILABLE"
fi

RESOLVED_ACCESS_LOGS=()
UNREADABLE_ACCESS_LOGS=()
if [ "${#CONFIG_ACCESS_LOGS[@]}" -gt 0 ]; then
  for p in ${CONFIG_ACCESS_LOGS[@]+"${CONFIG_ACCESS_LOGS[@]}"}; do
    if [ -r "$p" ]; then
      RESOLVED_ACCESS_LOGS+=("$p")
    else
      UNREADABLE_ACCESS_LOGS+=("$p")
    fi
  done
else
  for p in ${DEFAULT_ACCESS_LOGS[@]+"${DEFAULT_ACCESS_LOGS[@]}"}; do
    [ -r "$p" ] && [ -s "$p" ] && RESOLVED_ACCESS_LOGS+=("$p")
  done
fi

echo "===SPP:WATCH_FILES==="
SEEN_FILES="|"
for p in ${CONFIG_WATCH_FILES[@]+"${CONFIG_WATCH_FILES[@]}"} ${RESOLVED_ACCESS_LOGS[@]+"${RESOLVED_ACCESS_LOGS[@]}"}; do
  [ -z "$p" ] && continue
  case "$SEEN_FILES" in *"|$p|"*) continue ;; esac
  SEEN_FILES="${SEEN_FILES}${p}|"
  if [ -r "$p" ]; then
    stat -c '%s	%Y	%n' "$p" 2>/dev/null || true
  else
    printf 'MISSING\t0\t%s\n' "$p"
  fi
done

echo "===SPP:ACCESS_LOGS==="
for p in ${UNREADABLE_ACCESS_LOGS[@]+"${UNREADABLE_ACCESS_LOGS[@]}"}; do
  printf 'ACCESS_LOG_UNREADABLE\t%s\n' "$p"
done
if [ "${#RESOLVED_ACCESS_LOGS[@]}" -gt 0 ]; then
  if command -v python3 >/dev/null 2>&1; then
    ACCESS_LOG_PY=$(cat <<'PYEOF'
import json, random, re, sys, time
from datetime import datetime

rng = random.Random(42)
log_path = sys.argv[1]
hours = float(sys.argv[2])
slow_ms_thresh = float(sys.argv[3])
cutoff = time.time() - hours * 3600.0

LOCALE_RE = re.compile(r"^/(en|zh|zh-CN|zh-TW|zh-HK|ja|ko|de|fr|es|ru|it|pt|pt-BR|th|vi|id|ar|nl|pl|tr|uk|sv|da|fi|no|cs|hi)(?=/|$)")
UUID_RE = re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I)
HEX_RE = re.compile(r"/[0-9a-f]{16,64}(?=/|$|\.)", re.I)
HASH_SUFFIX_RE = re.compile(r"-[0-9a-f]{8,16}(\.[a-z0-9]{2,5})$", re.I)
NUM_RE = re.compile(r"/\d+(?=/|$)")
TZ_COMPACT_RE = re.compile(r"([+-]\d{2})(\d{2})$")

def norm_path(raw):
    p = (str(raw or "/").split("?")[0].strip()) or "/"
    p = LOCALE_RE.sub("/{locale}", p)
    p = UUID_RE.sub("<uuid>", p)
    p = HEX_RE.sub("/<hash>", p)
    p = HASH_SUFFIX_RE.sub(r"-<hash>\1", p)
    p = NUM_RE.sub("/<id>", p)
    return p

def parse_ts(obj):
    for k in ("StartUTC", "time", "time_iso8601", "timestamp", "ts"):
        v = obj.get(k)
        if v is None:
            continue
        if isinstance(v, (int, float)):
            return float(v) / 1000.0 if v > 1e12 else float(v)
        if isinstance(v, str):
            try:
                s = v.strip().replace("Z", "+00:00")
                s = TZ_COMPACT_RE.sub(r"\1:\2", s)
                if "." in s:
                    head, tail = s.split(".", 1)
                    tz_idx = max(tail.find("+"), tail.find("-"))
                    if tz_idx != -1:
                        frac = tail[:tz_idx][:6].ljust(6, "0")
                        s = f"{head}.{frac}{tail[tz_idx:]}"
                    else:
                        s = f"{head}.{tail[:6].ljust(6, '0')}"
                return datetime.fromisoformat(s).timestamp()
            except Exception:
                pass
    return None

def parse_sec_field(val):
    if val is None:
        return None
    s = str(val).split(",")[0].strip()
    if not s or s == "-":
        return None
    try:
        return float(s) * 1000.0
    except Exception:
        return None

sampled = 0
json_lines = 0
window_lines = 0
min_ts = None
max_ts = None
routes = {}

for line in sys.stdin:
    sampled += 1
    line = line.strip()
    if not line or not line.startswith("{"):
        continue
    try:
        obj = json.loads(line)
    except Exception:
        continue
    if not isinstance(obj, dict):
        continue
    json_lines += 1
    ts = parse_ts(obj)
    if ts is not None and ts < cutoff:
        continue
    window_lines += 1
    if ts is not None:
        min_ts = ts if min_ts is None else min(min_ts, ts)
        max_ts = ts if max_ts is None else max(max_ts, ts)

    req_nested = obj.get("request") if isinstance(obj.get("request"), dict) else {}
    host = str(obj.get("RequestHost") or obj.get("host") or obj.get("http_host") or req_nested.get("host") or "unknown").lower()
    method = str(obj.get("RequestMethod") or obj.get("request_method") or obj.get("method") or req_nested.get("method") or "GET").upper()
    path = norm_path(obj.get("RequestPath") or obj.get("uri") or obj.get("request_uri") or req_nested.get("uri") or "/")
    raw_status = obj.get("OriginStatus") or obj.get("DownstreamStatus") or obj.get("status") or 0
    try:
        status = int(raw_status)
    except Exception:
        status = 0

    dur_ms = 0.0
    try:
        if "OriginDuration" in obj or "Duration" in obj:
            od = obj.get("OriginDuration")
            dd = obj.get("Duration")
            raw_d = od if (od is not None and float(od) > 0) else (dd if dd is not None else 0)
            dur_ms = float(raw_d) / 1e6
        elif "duration" in obj:
            raw_d = float(obj.get("duration") or 0)
            dur_ms = raw_d * 1000.0 if raw_d < 10000 else raw_d / 1e6
        elif "upstream_response_time" in obj or "request_time" in obj:
            parsed_d = parse_sec_field(obj.get("upstream_response_time"))
            if parsed_d is None:
                parsed_d = parse_sec_field(obj.get("request_time"))
            dur_ms = parsed_d if parsed_d is not None else 0.0
    except Exception:
        dur_ms = 0.0

    key = (host, method, path)
    st = routes.get(key)
    if st is None:
        st = [0, 0, 0.0, 0.0, 0, 0, []]
        routes[key] = st
    st[0] += 1
    if dur_ms >= slow_ms_thresh:
        st[1] += 1
    st[2] += dur_ms
    if dur_ms > st[3]:
        st[3] = dur_ms
    if 400 <= status < 500:
        st[4] += 1
    elif status >= 500:
        st[5] += 1
    if len(st[6]) < 512:
        st[6].append(dur_ms)
    else:
        j = rng.randrange(st[0])
        if j < 512:
            st[6][j] = dur_ms

def pack(k, st):
    durs = sorted(st[6])
    p95 = durs[int(0.95 * (len(durs) - 1))] if durs else 0.0
    return {
        "host": k[0],
        "method": k[1],
        "path": k[2],
        "count": st[0],
        "slowCount": st[1],
        "avgMs": round(st[2] / st[0], 1) if st[0] else 0.0,
        "p95Ms": round(p95, 1),
        "maxMs": round(st[3], 1),
        "status4xx": st[4],
        "status5xx": st[5],
    }

all_packed = [pack(k, st) for k, st in routes.items()]
slow_top = sorted([r for r in all_packed if r["slowCount"] > 0], key=lambda r: (-r["slowCount"], -r["avgMs"]))[:60]
vol_top = sorted(all_packed, key=lambda r: -r["count"])[:40]
span_sec = round(max(1.0, (max_ts - min_ts)), 1) if (min_ts is not None and max_ts is not None and max_ts >= min_ts) else None
out = {
    "path": log_path,
    "sampledLines": sampled,
    "jsonLines": json_lines,
    "windowLines": window_lines,
    "spanSeconds": span_sec,
    "slowRoutes": slow_top,
    "topRoutes": vol_top,
}
print(json.dumps(out, separators=(",", ":")))
PYEOF
)
    for p in ${RESOLVED_ACCESS_LOGS[@]+"${RESOLVED_ACCESS_LOGS[@]}"}; do
      tail -n "$TAIL_LINES" "$p" 2>/dev/null | python3 -c "$ACCESS_LOG_PY" "$p" "$HOURS" "$SLOW_MS"
    done
  else
    echo "PYTHON3_UNAVAILABLE"
  fi
fi

echo "===SPP:SYSTEMD_UNITS==="
if [ "${#SYSTEMD_UNITS[@]}" -gt 0 ] && command -v systemctl >/dev/null 2>&1; then
  for u in ${SYSTEMD_UNITS[@]+"${SYSTEMD_UNITS[@]}"}; do
    active=$(systemctl show "$u" -p ActiveState --value 2>/dev/null || echo "unknown")
    sub=$(systemctl show "$u" -p SubState --value 2>/dev/null || echo "unknown")
    res=$(systemctl show "$u" -p Result --value 2>/dev/null || echo "")
    code=$(systemctl show "$u" -p ExecMainStatus --value 2>/dev/null || echo "0")
    ts=$(systemctl show "$u" -p ExecMainExitTimestamp --value 2>/dev/null || echo "")
    printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$u" "$active" "$sub" "$res" "$code" "$ts"
  done
fi
