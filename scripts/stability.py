"""Compare the person ids of the first and the last snapshot (SPEC 8, stability).

Reads build/results.duckdb (filled by keep_snapshot.py), writes the table `stability`
there and prints it. Fails if an account changed id for no known reason, or if an id
issued in the first snapshot does not resolve to a current one.

A change is explained when the account's group in the last snapshot, or the group it had
in the first one, holds an account touched by a reviewer decision of the last snapshot
(merge or keep_apart) or an account created after the first snapshot.
"""

import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
RESULTS_DB = ROOT / "build" / "results.duckdb"

QUERY = """
with snapshots as (
    select min(snapshot_date) as f1, max(snapshot_date) as f2 from accounts
),

old as (select a.* from accounts as a, snapshots as s where a.snapshot_date = s.f1),
new as (select a.* from accounts as a, snapshots as s where a.snapshot_date = s.f2),

-- what marks each account of the last snapshot: a decision on it, or being created after F1
account_flags as (
    select
        n.account_key,
        bool_or(d.decision = 'merge') as has_merge,
        bool_or(d.decision = 'keep_apart') as has_keep_apart,
        bool_or(cast(n.created_at as date) > (select f1 from snapshots)) as is_new
    from new as n
    left join decisions as d
        on d.snapshot_date = (select f2 from snapshots)
        and n.account_key in (d.account_key_a, d.account_key_b)
    group by n.account_key
),

-- every first-snapshot account with its id before and after
compared as (
    select
        o.account_key,
        o.person_id as old_person_id,
        n.person_id as new_person_id,
        o.email_norm is distinct from n.email_norm as email_changed
    from old as o
    inner join new as n using (account_key)
),

-- accounts that shared a group with each changed account, in either snapshot
neighbours as (
    select c.account_key, o2.account_key as other_key
    from compared as c
    inner join old as o2 on o2.person_id = c.old_person_id
    where c.old_person_id <> c.new_person_id
    union
    select c.account_key, n2.account_key
    from compared as c
    inner join new as n2 on n2.person_id = c.new_person_id
    where c.old_person_id <> c.new_person_id
),

causes as (
    select
        nb.account_key,
        case
            when bool_or(f.has_merge) then 'merge'
            when bool_or(f.is_new) then 'new_account'
            when bool_or(f.has_keep_apart) then 'keep_apart'
            else 'unexplained'
        end as cause
    from neighbours as nb
    inner join account_flags as f on f.account_key = nb.other_key
    group by nb.account_key
),

old_ids as (select distinct person_id from old)

select 1 as position, 'accounts_compared' as metric, count(*) as value from compared
union all select 2, 'accounts_id_changed', count(*) from causes
union all select 3, 'changed_by_merge_decision', count(*) filter (where cause = 'merge') from causes
union all select 4, 'changed_by_new_bridging_account', count(*) filter (where cause = 'new_account') from causes
union all select 5, 'changed_by_keep_apart_decision', count(*) filter (where cause = 'keep_apart') from causes
union all select 6, 'changed_unexplained', count(*) filter (where cause = 'unexplained') from causes
union all select 7, 'old_ids', count(*) from old_ids
union all
select 8, 'old_ids_resolving', count(*)
from old_ids as i
where exists (
    select 1 from redirects as r, snapshots as s
    where r.snapshot_date = s.f2 and r.issued_person_id = i.person_id and r.current_person_id is not null
)
union all select 9, 'accounts_changed_if_id_from_email', count(*) filter (where email_changed) from compared
"""


def main() -> None:
    con = duckdb.connect(str(RESULTS_DB))
    snapshots = con.execute("select count(distinct snapshot_date) from accounts").fetchone()[0]
    if snapshots < 2:
        sys.exit("results.duckdb needs two snapshots: run make stability")
    con.execute(f"create or replace table stability as {QUERY}")
    rows = dict(con.execute("select metric, value from stability order by position").fetchall())
    for metric, value in rows.items():
        print(f"{metric:<36}{value:>6}")

    problems = []
    if rows["changed_unexplained"] > 0:
        problems.append(f"{rows['changed_unexplained']} accounts changed id with no known reason")
    if rows["old_ids_resolving"] != rows["old_ids"]:
        problems.append("some first-snapshot ids do not resolve to a current id")
    if problems:
        sys.exit("STABILITY FAILED: " + "; ".join(problems))
    print("Stability OK: every id change is explained and every old id resolves.")


if __name__ == "__main__":
    main()
