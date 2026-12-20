#!/usr/bin/env node
/**
 * Merge a fresh LinkedIn Data Export directory (Positions.csv, Education.csv, Certifications.csv)
 * into explorer/src/data/resume.json without overwriting curated Independent Research entries.
 *
 * Usage:
 *   node explorer/scripts/import-linkedin.mjs /path/to/Basic_LinkedInDataExport
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const resumePath = path.resolve(__dirname, '../src/data/resume.json');

function parseCsv(text) {
  const rows = [];
  let row = [];
  let field = '';
  let inQuotes = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (inQuotes) {
      if (ch === '"' && text[i + 1] === '"') {
        field += '"';
        i++;
      } else if (ch === '"') {
        inQuotes = false;
      } else {
        field += ch;
      }
    } else if (ch === '"') {
      inQuotes = true;
    } else if (ch === ',') {
      row.push(field);
      field = '';
    } else if (ch === '\n' || ch === '\r') {
      if (ch === '\r' && text[i + 1] === '\n') i++;
      row.push(field);
      if (row.some((cell) => cell.length > 0)) rows.push(row);
      row = [];
      field = '';
    } else {
      field += ch;
    }
  }
  if (field.length > 0 || row.length > 0) {
    row.push(field);
    rows.push(row);
  }
  if (rows.length === 0) return [];
  const headers = rows[0].map((h) => h.trim());
  return rows.slice(1).map((r) => {
    const obj = {};
    headers.forEach((h, idx) => {
      obj[h] = (r[idx] ?? '').trim();
    });
    return obj;
  });
}

const exportDir = process.argv[2];
if (!exportDir || !fs.existsSync(exportDir)) {
  console.error('Usage: node explorer/scripts/import-linkedin.mjs <path-to-linkedin-export-dir>');
  process.exit(1);
}

const resume = JSON.parse(fs.readFileSync(resumePath, 'utf8'));
const posCsv = path.join(exportDir, 'Positions.csv');
if (fs.existsSync(posCsv)) {
  const positions = parseCsv(fs.readFileSync(posCsv, 'utf8'));
  const existingKeys = new Set(resume.work.map((w) => `${w.name}::${w.startDate}`.toLowerCase()));
  let added = 0;
  for (const p of positions) {
    if (!p['Company Name'] || p['Company Name'].includes('SDS Industry Consortium')) continue;
    const key = `${p['Company Name']}::${p['Started On']}`.toLowerCase();
    if (!existingKeys.has(key)) {
      resume.work.unshift({
        name: p['Company Name'],
        position: p['Title'],
        location: p['Location'] || '',
        startDate: p['Started On'] || '',
        endDate: p['Finished On'] || 'Present',
        includeInPdf: true,
        summary: (p['Description'] || '').replace(/\s+/g, ' ').trim(),
        highlights: [],
      });
      added++;
    }
  }
  console.log(`Checked Positions.csv (${positions.length} rows, ${added} new role(s) added).`);
}

resume.meta.lastUpdated = new Date().toISOString().slice(0, 10);
fs.writeFileSync(resumePath, JSON.stringify(resume, null, 2) + '\n', 'utf8');
console.log(`Updated ${resumePath}. Run 'npm --prefix explorer run resume:pdf' to rebuild Markdown, JSON, and PDF.`);
