#!/bin/bash
# per repo: issues90 prs90 uniq_authors(first 200 issues + 200 prs) commits90 owner
D=2026-09-16
s(){ sleep 2.2; gh api -X GET "$@" 2>/dev/null; }
while read r; do
 own=${r%%/*}
 iss=0; prs=0; : > /tmp/auth_$$
 for t in issue pull-request; do
  for p in 1 2; do
   out=$(s search/issues -f q="repo:$r is:$t created:>$D" -f per_page=100 -f page=$p --jq '"\(.total_count)\n" + ([.items[].user.login]|join("\n"))')
   tc=$(echo "$out"|head -1); echo "$out"|tail -n +2 >> /tmp/auth_$$
   [ "$t" = issue ] && iss=$tc || prs=$tc
   [ "${tc:-0}" -le $((p*100)) ] && break
  done
 done
 ua=$(grep -v '^$' /tmp/auth_$$ | grep -vix "$own" | grep -v '\[bot\]$' | sort -u | wc -l)
 cm=$(s search/commits -f q="repo:$r committer-date:>$D" --jq '.total_count')
 lc=$(s search/commits -f q="repo:$r" -f sort=committer-date -f per_page=1 --jq '.items[0].commit.committer.date[:10]')
 echo -e "$r\t$iss\t$prs\t$ua\t$cm\t$lc"
done
