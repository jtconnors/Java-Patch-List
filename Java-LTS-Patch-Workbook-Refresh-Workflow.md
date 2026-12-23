# Java LTS patch workbook refresh

Open this repository in Codex with Python 3, the bundled spreadsheet runtime, and network access. Run this prompt when you want to check for new Oracle Java LTS releases or revised patch counts:

> Run `Java-LTS-Patch-Workbook-Refresh-Workflow.md` through today. If there are new releases or patch-count changes, generate and validate the workbook. Leave the changes in the working tree for review.

To refresh through a specific date, substitute an ISO date (`YYYY-MM-DD`) for “today.”

## Check for new releases

1. Open the workbook linked under the [current snapshot in the README](README.md). Read the release versions in column B of each JDK tab. Use the listed versions as the baseline because the snapshot date and the latest Oracle release date can differ.
2. Read the current [release timeline](https://ops.java/releases/) and [JSON catalog](https://ops.java/releases.json). Apply the selection rules in [the collector](collect_releases.py). Include delivered releases through the requested cutoff with Oracle release notes, starting with JDK 8 GA and including GA for each subsequent LTS family. Exclude `8u511b32` and `8u511b33`. Compare version identifiers with the baseline so a release added to the catalog after its release date is still detected.
3. If the requested cutoff covers the baseline, reconcile its counts even when the catalog has no additional eligible versions. Generate a workbook if a release was added or any patch count changed. When neither changed and the totals reconcile, report that the current snapshot is up to date and leave it in place. For an earlier cutoff, generate a historical snapshot and keep the README pointing to the current snapshot.

## Reconcile patch counts

1. For each LTS tab, sum the individual numeric patch counts excluding GA and compare the sum with **Total Patch Count Since GA**. Use the same rows to run one bulk OpenJDK JIRA query for that LTS. Put their exact `JIRA fixVersion` labels, including any `-oracle` suffixes, in a single `fixVersion in (...)` clause. Keep the collector's filters for project `JDK`, `standardIssueTypes()`, and resolutions `Fixed` and `Delivered`. A tab with only GA has a post-GA total of zero and needs no bulk query.
2. If the JIRA total differs from the row sum, query the individual fixVersions starting with the newest update and work backward. Record each difference and recalculate the sum with the live counts as you go. Continue until the corrected sum matches the bulk total and you reach an older update whose count is unchanged, or you have checked every post-GA update. An unchanged row alone is insufficient while a difference remains.
3. If a difference remains after all rows are checked, rerun the bulk query to check for changes during the review. A multi-version query counts each matching JIRA issue once, even if the issue appears under multiple fixVersions. Verify any overlap by comparing issue keys, report it separately, and keep the workbook total based on the individual update counts. Treat an unexplained difference as a validation failure.

## Generate the workbook

From the repository root, replace `YYYY-MM-DD` with the requested cutoff and run:

```sh
sh refresh.sh YYYY-MM-DD /tmp/java-patch-list-review.xlsx
```

Use a unique temporary output path if that file already exists. The script fetches the catalog and runs the `oraclejdk-issue-count` query against OpenJDK JIRA using the catalog's `jbsVersion` for each release. It counts standard issues marked Fixed or Delivered and excludes subtasks. Historical snapshots use current JIRA counts for releases published by the cutoff.

## Validate and save

1. Reopen the staged workbook and compare it with the eligible release set. Check that each LTS tab starts with its GA, release versions are unique, and release dates and counts are stored as dates and numbers. Verify that the Oracle release-notes and OpenJDK JIRA links point to the listed update and fixVersion. Check any blank count against the source and confirm that its note explains the gap. Treat a successful query with zero matches as a numeric zero.
2. Reconcile the staged workbook with the bulk queries using the steps above. Check that **Total Patch Count Since GA** covers every listed update and excludes the GA row. If the newest-to-oldest check finds counts that changed during generation, regenerate the staged workbook and verify the totals before saving. Compare prior rows with the baseline and report each changed fixVersion with its old and new count.
3. Once validation passes, save the workbook at `outputs/Java-Patch-List-YYYY-MM-DD.xlsx` using the requested cutoff. Keep prior dated snapshots. When the refresh advances the current snapshot, update the README download link and latest Oracle release date. If validation fails, preserve the current snapshot and report the failure.
4. Return the workbook link, any new releases and changed patch counts, and the verified per-LTS totals. Leave the files in the working tree for review.
