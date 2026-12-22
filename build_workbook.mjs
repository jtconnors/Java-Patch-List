import fs from 'node:fs/promises';
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';

const [dataPath, outputPath, previewPrefix] = process.argv.slice(2);
const require = createRequire(import.meta.url);
const paths = process.env.JAVA_PATCH_NODE_MODULES;
const toolPath = require.resolve('@oai/artifact-tool', paths ? { paths: [paths] } : undefined);
const { FileBlob, SpreadsheetFile, Workbook } = await import(pathToFileURL(toolPath));

const { through, catalogDate, releases } = JSON.parse(await fs.readFile(dataPath, 'utf8'));
const workbook = Workbook.create();
const headers = ['Update', 'Release date', 'LTS JDK', 'Type', 'Patches', 'JIRA fixVersion', 'Count notes', 'OpenJDK JIRA', 'Oracle source'];
const dateSerial = date => Date.parse(date) / 86_400_000 + 25_569;
const families = new Map();
for (const release of releases) {
  if (!families.has(release.family)) families.set(release.family, []);
  families.get(release.family).push(release);
}

function addFamilySheet(family, updates) {
  const sheet = workbook.worksheets.add(`JDK ${family}`);
  const lastRow = 9 + updates.length;
  const values = updates.map(row => [
    row.version, dateSerial(row.date), row.family, row.type, row.patches,
    row.fixVersion, row.status, 'Issue query', 'Release notes',
  ]);

  sheet.showGridLines = false;
  sheet.freezePanes.freezeRows(9);
  const part = address => sheet.getRange(address);
  part(`A2:J${lastRow}`).format.font = { name: 'Helvetica Neue', size: 10, color: '#242D35' };
  part(`A2:J${lastRow}`).format.verticalAlignment = 'center';
  part('A:A').format.columnWidth = 2.83203125;
  const widths = [17, 16, 12, 10, 12, 25, 29, 17, 17];
  for (const [index, width] of widths.entries()) {
    const column = String.fromCharCode(66 + index);
    part(`${column}:${column}`).format.columnWidth = width;
  }

  part('A2').values = [['x']];
  part('A2').format.font.color = '#9BABB6';
  part('B2').values = [[`Oracle JDK ${family} Patch List`]];
  part('B2').format.font = { name: 'Helvetica Neue', size: 14, bold: true, color: '#233B50' };
  part('B2:J2').format.borders = { bottom: { style: 'thin', color: '#ADC4D1' } };
  part('B2:J2').format.rowHeight = 23;
  part('B3').values = [[sheet.name]];
  part('B5').values = [[`Release cutoff ${through}. Release catalog dated ${catalogDate}.`]];
  part('B6').values = [['Patches count Fixed or Delivered standard JIRA issues for the listed fixVersion. Subtasks are excluded.']];
  part('B5:J6').format.font.italic = true;
  part('B7').values = [['JDK release timeline']];
  part('B7').format.font = { color: '#285C79', underline: 'single' };

  part(`B10:J${lastRow}`).values = values;
  part('B8').values = [['Total Patch Count Since GA']];
  part('F8').formulas = [[`=SUMIF(E10:E${lastRow},"<>GA",F10:F${lastRow})`]];
  part('B8:F8').format.font.bold = true;
  part('B8:F8').format.fill = '#E7F0F5';
  part('F8').setNumberFormat('#,##0');
  part('F8').format.horizontalAlignment = 'right';
  part('B9:J9').values = [headers];
  part('B9:J9').format.fill = '#F2F2F2';
  part('B9:J9').format.font.bold = true;
  part('B9:J9').format.horizontalAlignment = 'center';
  part(`B9:J${lastRow}`).format.rowHeight = 14;
  part(`C10:C${lastRow}`).setNumberFormat('yyyy-mm-dd');
  part(`F10:F${lastRow}`).setNumberFormat('#,##0');
  part(`F10:F${lastRow}`).format.horizontalAlignment = 'right';
  part(`D10:E${lastRow}`).format.horizontalAlignment = 'center';
  part(`G10:G${lastRow}`).format.horizontalAlignment = 'center';
  part(`I10:J${lastRow}`).format.font = { color: '#285C79', underline: 'single' };

  for (const [index, row] of updates.entries()) {
    if (row.type === 'GA') {
      part(`B${index + 10}:H${index + 10}`).format.fill = '#E7F0F5';
      part(`B${index + 10}:H${index + 10}`).format.font.bold = true;
    }
  }
  const patchTotal = updates.reduce((sum, row) => sum + (row.type === 'GA' ? 0 : row.patches ?? 0), 0);
  return { name: sheet.name, lastRow, values, patchTotal };
}

const sheets = [...families.keys()].sort((a, b) => a - b)
  .map(family => addFamilySheet(family, families.get(family)));
workbook.recalculate();
if (previewPrefix) {
  for (const { name, lastRow } of sheets) {
    const image = await workbook.render({
      sheetName: name, range: `A1:J${Math.min(25, lastRow)}`, scale: 1, format: 'png',
    });
    await fs.writeFile(`${previewPrefix}-${name.replace(' ', '-')}.png`, new Uint8Array(await image.arrayBuffer()));
  }
}
const output = await SpreadsheetFile.exportXlsx(workbook);
await output.save(outputPath);

const reopened = await SpreadsheetFile.importXlsx(await FileBlob.load(outputPath));
const normalize = rows => JSON.stringify(rows.map(row => row.map(value => value ?? '')));
for (const { name, lastRow, values, patchTotal } of sheets) {
  const sheet = reopened.worksheets.getItem(name);
  const actual = sheet.getRange(`B10:J${lastRow}`).values;
  if (normalize(actual) !== normalize(values) || sheet.getRange('F8').values[0][0] !== patchTotal) {
    throw new Error(`Exported workbook values differ from the release data on ${name}`);
  }
}
