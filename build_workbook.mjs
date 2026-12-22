import fs from 'node:fs/promises';
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';

const [dataPath, outputPath, previewPath] = process.argv.slice(2);
const require = createRequire(import.meta.url);
const paths = process.env.JAVA_PATCH_NODE_MODULES;
const toolPath = require.resolve('@oai/artifact-tool', paths ? { paths: [paths] } : undefined);
const { FileBlob, SpreadsheetFile, Workbook } = await import(pathToFileURL(toolPath));

const { through, catalogDate, releases } = JSON.parse(await fs.readFile(dataPath, 'utf8'));
const workbook = Workbook.create();
const sheet = workbook.worksheets.add('LTS Updates');
const lastRow = 9 + releases.length;
const headers = ['Update', 'Release date', 'LTS JDK', 'Type', 'Patches', 'JIRA fixVersion', 'Count notes', 'OpenJDK JIRA', 'Oracle source'];
const dateSerial = date => Date.parse(date) / 86_400_000 + 25_569;
const values = releases.map(row => [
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
part('B2').values = [['Oracle Java LTS Patch List']];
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

for (const [index, row] of releases.entries()) {
  if (row.type === 'GA') {
    part(`B${index + 10}:H${index + 10}`).format.fill = '#E7F0F5';
    part(`B${index + 10}:H${index + 10}`).format.font.bold = true;
  }
}

workbook.recalculate();
if (previewPath) {
  const image = await workbook.render({ sheetName: sheet.name, range: 'A1:J25', scale: 1, format: 'png' });
  await fs.writeFile(previewPath, new Uint8Array(await image.arrayBuffer()));
}
const output = await SpreadsheetFile.exportXlsx(workbook);
await output.save(outputPath);

const reopened = await SpreadsheetFile.importXlsx(await FileBlob.load(outputPath));
const actual = reopened.worksheets.getItem(sheet.name).getRange(`B10:J${lastRow}`).values;
if (JSON.stringify(actual.map(row => row.map(value => value ?? ''))) !==
    JSON.stringify(values.map(row => row.map(value => value ?? '')))) {
  throw new Error('Exported workbook values differ from the release data');
}
