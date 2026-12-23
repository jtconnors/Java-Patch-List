# Java Patch List

Oracle Java LTS release history and OpenJDK JIRA patch counts, starting with JDK 8 GA on March 18, 2014. The project follows the workbook snapshot workflow in [Java CVE List](https://github.com/jtconnors/Java-CVE-List).

[Download the December 22, 2026 workbook](outputs/Java-Patch-List-2026-12-22.xlsx). The workbook has one tab per LTS family, starting with its GA release. The latest release in this snapshot is dated November 17, 2026.

## Refresh the workbook

Use the [manual refresh workflow](Java-LTS-Patch-Workbook-Refresh-Workflow.md) in Codex to check for new Oracle LTS releases and reconcile patch counts with OpenJDK JIRA.

To generate a workbook directly, run `sh refresh.sh` from this repository in a Codex workspace with Python 3 and the bundled spreadsheet runtime. The script uses today's release cutoff and writes `outputs/Java-Patch-List-YYYY-MM-DD.xlsx`.

```sh
sh refresh.sh 2026-12-22
```

Pass an output path as the second argument to use a different filename. For a nondefault Codex runtime location, set `JAVA_PATCH_RUNTIME` to the bundled Node directory, or set `JAVA_PATCH_NODE` and `JAVA_PATCH_NODE_MODULES` individually. The refresh re-queries historical totals. A historical cutoff filters release dates while JIRA returns its current counts. The script replaces the output only after successful collection and export.

## Sources and counting rules

- The [JDK release timeline](https://ops.java/releases/) and its [JSON catalog](https://ops.java/releases.json) provide Oracle release versions, dates, release types, release notes, and JIRA labels. The workbook includes delivered LTS releases with Oracle release notes, including each GA, CPUs, PSUs, and listed out-of-band releases. Planned releases and limited-distribution builds fall outside this catalog's release timeline.
- `Patches` is the total OpenJDK JIRA reports for the exact `JIRA fixVersion` shown in that row. The release feed supplies Oracle-specific labels such as `11.0.29-oracle`. The JIRA and Oracle release-note links appear alongside each update.
- `Total Patch Count Since GA` sums the patch counts for the listed updates on each tab and excludes the GA count. The workbook omits `8u511b32` and `8u511b33`, which share the `8u511` JIRA label.
- The `oraclejdk-issue-count` query excludes subtasks through `standardIssueTypes()`. The count covers JIRA records visible to an anonymous caller. A zero is a successful query with zero matches. If JIRA lacks a distinct label for a build, its patch count is blank and the note identifies the shared label or missing fixVersion.

```jql
project = JDK
AND issuetype in standardIssueTypes()
AND resolution in (Fixed, Delivered)
AND fixVersion in (<JIRA fixVersion>)
ORDER BY fixVersion ASC
```
