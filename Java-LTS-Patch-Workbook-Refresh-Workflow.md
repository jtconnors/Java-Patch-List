# Java LTS patch workbook refresh

Open this repository in Codex with Python 3, the bundled spreadsheet runtime, and network access. Run this prompt when you want to check for new Oracle Java LTS updates:

> Run `Java-LTS-Patch-Workbook-Refresh-Workflow.md` through today. If new releases are available, generate and validate the workbook. Leave the changes in the working tree for review.

To refresh through a specific date, substitute an ISO date (`YYYY-MM-DD`) for “today.”

## Check for new releases

1. Open the workbook linked under the [current snapshot in the README](README.md). Read the release versions in column B of each JDK tab. Use the listed versions as the baseline because the snapshot date and the latest Oracle release date can differ.
2. Read the current [release timeline](https://ops.java/releases/) and [JSON catalog](https://ops.java/releases.json). Apply the selection rules in [the collector](collect_releases.py). Include delivered releases through the requested cutoff with Oracle release notes, starting with JDK 8 GA and including GA for each subsequent LTS family. Exclude `8u511b32` and `8u511b33`. Compare version identifiers with the baseline so a release added to the catalog after its release date is still detected.
3. If the catalog contains no additional eligible versions and the requested cutoff covers all baseline versions, report that the current snapshot is up to date. Leave the workbook and README as they are. For an earlier cutoff, generate a historical snapshot through that date and keep the README pointing to the current snapshot.

## Generate the workbook

From the repository root, replace `YYYY-MM-DD` with the requested cutoff and run:

```sh
sh refresh.sh YYYY-MM-DD /tmp/java-patch-list-review.xlsx
```

Use a unique temporary output path if that file already exists. The script fetches the catalog and runs the `oraclejdk-issue-count` query against OpenJDK JIRA using the catalog's `jbsVersion` for each release. It counts standard issues marked Fixed or Delivered and excludes subtasks. Historical snapshots use current JIRA counts for releases published by the cutoff.

## Validate and save

1. Reopen the staged workbook and compare it with the eligible release set. Check that each LTS tab starts with its GA, release versions are unique, and release dates and counts are stored as dates and numbers. Verify that the Oracle release-notes and OpenJDK JIRA links point to the listed update and fixVersion. Check any blank count against the source and confirm that its note explains the gap. Treat a successful query with zero matches as a numeric zero.
2. On each tab, independently sum the numeric counts for the post-GA rows and compare the result with **Total Patch Count Since GA**. Check that the formula covers every listed update and excludes the GA row. Compare prior rows with the baseline and report any historical JIRA counts that changed.
3. Once validation passes, save the workbook at `outputs/Java-Patch-List-YYYY-MM-DD.xlsx` using the requested cutoff. Keep prior dated snapshots. When the refresh advances the current snapshot, update the README download link and latest Oracle release date. If validation fails, preserve the current snapshot and report the failure.
4. Return the workbook link, the new releases with their patch counts, and the verified per-LTS totals. Leave the files in the working tree for review.
