#!/bin/sh
set -eu

repo_dir=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
mysql_bin=${MYSQL_BIN:-mysql}

if ! command -v "$mysql_bin" >/dev/null 2>&1; then
    printf '%s\n' 'MySQL client not found. Set MYSQL_BIN to its full path.' >&2
    exit 2
fi

result_file=$(mktemp "${TMPDIR:-/tmp}/gamevault-check.XXXXXX")
trap 'rm -f "$result_file"' EXIT HUP INT TERM

if ! "$mysql_bin" "$@" --batch --skip-column-names < "$repo_dir/sql/verify.sql" > "$result_file"; then
    printf '%s\n' 'MySQL could not complete the schema checks.' >&2
    exit 2
fi

awk -F '\t' '
    BEGIN { count = 0; failures = 0 }
    NF == 4 {
        count++
        printf "%-4s  %-34s expected: %-18s actual: %s\n", $4, $1, $2, $3
        if ($4 != "PASS") failures++
        next
    }
    { failures++; print "Unexpected MySQL output: " $0 }
    END {
        if (count == 0) {
            print "No schema check results returned."
            exit 1
        }
        printf "\n%d checks, %d failed.\n", count, failures
        exit (failures > 0)
    }
' "$result_file"
