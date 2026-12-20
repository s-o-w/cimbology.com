import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const explorerDir = path.resolve(__dirname, '..');
const dataPath = path.join(explorerDir, 'src/data/resume.json');
const mdOutPath = path.join(explorerDir, 'src/content/docs/about/resume.md');
const publicJsonOutPath = path.join(explorerDir, 'public/resume.json');
const pdfOutPath = path.join(explorerDir, 'public/Shawn-Weekly-Resume.pdf');

const resume = JSON.parse(fs.readFileSync(dataPath, 'utf8'));

function escHtml(s) {
  return String(s ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function buildMarkdown(r) {
  const lines = [];
  lines.push('---');
  lines.push('title: Resume / CV');
  lines.push(
    `description: ${JSON.stringify(
      `Career overview, leadership history, and independent IEC CIM & knowledge graph research of ${r.basics.name}.`
    )}`
  );
  lines.push('---');
  lines.push('');
  lines.push(`**${r.basics.name}**`);
  lines.push(`${r.basics.label}`);
  lines.push(`${r.basics.location.city}, ${r.basics.location.region} | Last updated: ${r.meta.lastUpdated}`);
  lines.push('');
  lines.push('<div class="resume-actions" style="display:flex;flex-wrap:wrap;gap:0.75rem;margin:1.25rem 0;">');
  lines.push(
    '  <a href="/Shawn-Weekly-Resume.pdf" download style="display:inline-block;padding:0.55rem 1rem;border-radius:6px;background:var(--sl-color-accent);color:#fff;font-weight:600;text-decoration:none;">Download PDF Resume</a>'
  );
  lines.push(
    '  <a href="/resume.json" download style="display:inline-block;padding:0.55rem 1rem;border-radius:6px;border:1px solid var(--sl-color-hairline);font-weight:600;text-decoration:none;">Download JSON Resume</a>'
  );
  lines.push(
    '  <a href="https://www.linkedin.com/in/shawn-o-weekly" target="_blank" rel="noopener" style="display:inline-block;padding:0.55rem 1rem;border-radius:6px;border:1px solid var(--sl-color-hairline);font-weight:600;text-decoration:none;">LinkedIn Profile</a>'
  );
  lines.push('</div>');
  lines.push('');
  lines.push(`*${r.meta.disclaimer}*`);
  lines.push('');
  lines.push('## Summary');
  lines.push('');
  lines.push(r.basics.summary);
  lines.push('');
  lines.push('## Independent Research & Open Source');
  lines.push('');
  for (const item of r.independentResearch) {
    const link = item.siteUrl || item.url;
    lines.push(`- **[${item.name}](${link})** *(${item.period})*: ${item.summary}`);
  }
  lines.push('');
  lines.push('## Career Experience');
  lines.push('');
  for (const role of r.work) {
    const loc = role.location ? ` | ${role.location}` : '';
    lines.push(`### ${role.position}`);
    lines.push(`**${role.name}** *(${role.startDate} to ${role.endDate}${loc})*`);
    lines.push('');
    if (role.summary) {
      lines.push(role.summary);
      lines.push('');
    }
    if (role.highlights && role.highlights.length > 0) {
      for (const h of role.highlights) {
        lines.push(`- ${h}`);
      }
      lines.push('');
    }
  }
  lines.push('## Industry Leadership');
  lines.push('');
  for (const inv of r.industryInvolvement) {
    lines.push(`- **${inv.role}**, ${inv.organization} *(${inv.period})*`);
  }
  lines.push('');
  lines.push('## Core Competencies');
  lines.push('');
  for (const c of r.coreCompetencies) {
    lines.push(`- **${c.group}:** ${c.items.join(', ')}`);
  }
  lines.push('');
  lines.push('## Education');
  lines.push('');
  for (const edu of r.education) {
    const dates = edu.startDate || edu.endDate ? ` *(${edu.startDate} - ${edu.endDate})*` : '';
    const area = edu.area && !edu.studyType.includes(edu.area) ? ` in ${edu.area}` : '';
    lines.push(`- **${edu.studyType}${area}**, ${edu.institution}${dates}`);
  }
  lines.push('');
  lines.push('## Selected Certifications');
  lines.push('');
  for (const cert of r.certifications) {
    const title = cert.url ? `[${cert.name}](${cert.url})` : cert.name;
    lines.push(`- **${title}**, ${cert.issuer} *(${cert.date})*`);
  }
  lines.push('');
  lines.push('## Selected Publications, Podcasts & Talks');
  lines.push('');
  lines.push('### Articles');
  for (const a of r.selectedMedia.articles) {
    const title = a.url ? `[${a.title}](${a.url})` : a.title;
    lines.push(`- ${title}, *${a.publisher}* (${a.date})`);
  }
  lines.push('');
  lines.push('### Podcasts & Conference Talks');
  for (const t of r.selectedMedia.podcastsAndTalks) {
    const title = t.url ? `[${t.title}](${t.url})` : t.title;
    lines.push(`- ${title}, *${t.venue}* (${t.date})`);
  }
  lines.push('');
  lines.push('For the complete media, podcast, and conference archive, see [About Shawn Weekly](/about/).');
  lines.push('');
  return lines.join('\n');
}

function buildPrintHtml(r) {
  const workHtml = r.work
    .filter((w) => w.includeInPdf !== false)
    .map((w) => {
      const bullets =
        w.highlights && w.highlights.length > 0
          ? `<ul>${w.highlights.map((h) => `<li>${escHtml(h)}</li>`).join('')}</ul>`
          : '';
      return `
      <div class="role">
        <div class="role-header">
          <div><span class="role-title">${escHtml(w.position)}</span> <span class="role-org">| ${escHtml(w.name)}</span></div>
          <div class="role-dates">${escHtml(w.startDate)} - ${escHtml(w.endDate)}</div>
        </div>
        ${w.summary ? `<p class="role-summary">${escHtml(w.summary)}</p>` : ''}
        ${bullets}
      </div>`;
    })
    .join('\n');

  const researchHtml = r.independentResearch
    .map(
      (item) => `
      <div class="research-item">
        <div class="role-header">
          <div><span class="role-title">${escHtml(item.name)}</span></div>
          <div class="role-dates">${escHtml(item.period)}</div>
        </div>
        <p class="role-summary">${escHtml(item.summary)} <span class="muted">(${escHtml(item.url)})</span></p>
      </div>`
    )
    .join('\n');

  const skillsHtml = r.coreCompetencies
    .map(
      (c) => `<div><strong>${escHtml(c.group)}:</strong> ${escHtml(c.items.join(', '))}</div>`
    )
    .join('\n');

  const eduHtml = r.education
    .map((e) => {
      const dates = e.startDate && e.endDate ? ` (${e.startDate}-${e.endDate})` : '';
      const area = e.area && !e.studyType.includes(e.area) ? `, ${e.area}` : '';
      return `<li><strong>${escHtml(e.studyType)}${escHtml(area)}</strong>, ${escHtml(e.institution)}${escHtml(dates)}</li>`;
    })
    .join('');

  const invHtml = r.industryInvolvement
    .map((i) => `<li><strong>${escHtml(i.role)}</strong>, SDSIC (${escHtml(i.period)})</li>`)
    .join('');

  const certHtml = r.certifications
    .map((c) => `<li><strong>${escHtml(c.name)}</strong>, ${escHtml(c.issuer)} (${escHtml(c.date)})</li>`)
    .join('');

  const mediaHtml = [
    ...r.selectedMedia.articles.slice(0, 2).map((a) => `${a.title} (${a.publisher}, ${a.date})`),
    ...r.selectedMedia.podcastsAndTalks.slice(0, 3).map((t) => `${t.title} (${t.venue}, ${t.date})`),
  ]
    .map((s) => `<li>${escHtml(s)}</li>`)
    .join('');

  return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>${escHtml(r.basics.name)} - Resume</title>
<style>
  @page {
    size: letter;
    margin: 0.40in 0.50in;
  }
  * { box-sizing: border-box; }
  body {
    font-family: "Inter", "Segoe UI", system-ui, -apple-system, sans-serif;
    color: #1c2420;
    font-size: 8.75pt;
    line-height: 1.31;
    margin: 0;
    padding: 0;
  }
  header {
    border-bottom: 2px solid #2c5f2d;
    padding-bottom: 5pt;
    margin-bottom: 7pt;
  }
  h1 {
    font-size: 18pt;
    margin: 0 0 1.5pt 0;
    color: #163317;
    letter-spacing: -0.01em;
  }
  .headline {
    font-size: 9.4pt;
    font-weight: 600;
    color: #2c5f2d;
    margin: 0 0 3pt 0;
  }
  .contact {
    font-size: 8.2pt;
    color: #46534b;
  }
  .contact a {
    color: #2c5f2d;
    text-decoration: none;
  }
  h2 {
    font-size: 9.6pt;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #2c5f2d;
    border-bottom: 1px solid #d5ded7;
    padding-bottom: 1.5pt;
    margin: 7pt 0 4pt 0;
    break-after: avoid;
  }
  p { margin: 0 0 3pt 0; }
  .role, .research-item {
    margin-bottom: 4.5pt;
    break-inside: avoid;
  }
  .role-header {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 8pt;
  }
  .role-title {
    font-weight: 700;
    color: #162019;
  }
  .role-org {
    font-weight: 600;
    color: #36453c;
  }
  .role-dates {
    font-size: 8.3pt;
    color: #4c5c52;
    white-space: nowrap;
  }
  .role-summary {
    margin: 1.5pt 0 2pt 0;
    color: #27332c;
  }
  ul {
    margin: 1.5pt 0 0 0;
    padding-left: 14pt;
  }
  li { margin-bottom: 1.5pt; }
  .skills-grid {
    display: grid;
    gap: 2.5pt;
    font-size: 8.6pt;
  }
  .two-col {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 14pt;
  }
  .muted { color: #54645a; font-size: 8.1pt; }
  footer {
    margin-top: 8pt;
    padding-top: 4pt;
    border-top: 1px solid #d5ded7;
    font-size: 7.9pt;
    color: #54645a;
    display: flex;
    justify-content: space-between;
  }
</style>
</head>
<body>
  <header>
    <h1>${escHtml(r.basics.name)}</h1>
    <div class="headline">${escHtml(r.basics.label)}</div>
    <div class="contact">
      ${escHtml(r.basics.location.city)}, ${escHtml(r.basics.location.region)}
      &nbsp;|&nbsp; <a href="https://cimbology.com">cimbology.com</a>
      &nbsp;|&nbsp; <a href="https://www.linkedin.com/in/shawn-o-weekly">linkedin.com/in/shawn-o-weekly</a>
      &nbsp;|&nbsp; <a href="https://github.com/s-o-w">github.com/s-o-w</a>
    </div>
  </header>

  <section>
    <h2>Executive Summary</h2>
    <p>${escHtml(r.basics.summary)}</p>
  </section>

  <section>
    <h2>Independent Research &amp; Open Source (cimbology.com)</h2>
    ${researchHtml}
  </section>

  <section>
    <h2>Career Experience</h2>
    ${workHtml}
  </section>

  <section>
    <h2>Core Competencies</h2>
    <div class="skills-grid">
      ${skillsHtml}
    </div>
  </section>

  <div class="two-col">
    <section>
      <h2>Education &amp; Certifications</h2>
      <ul>${eduHtml}${certHtml}</ul>
    </section>
    <section>
      <h2>Industry Leadership &amp; Media</h2>
      <ul>${invHtml}${mediaHtml}</ul>
    </section>
  </div>

  <footer>
    <span>Full web CV &amp; media archive: https://cimbology.com/about/resume/</span>
    <span>Updated ${escHtml(r.meta.lastUpdated)}</span>
  </footer>
</body>
</html>`;
}

// 1. Write web Markdown page
fs.mkdirSync(path.dirname(mdOutPath), { recursive: true });
fs.writeFileSync(mdOutPath, buildMarkdown(resume), 'utf8');

// 2. Write public JSON Resume copy
fs.mkdirSync(path.dirname(publicJsonOutPath), { recursive: true });
fs.writeFileSync(publicJsonOutPath, JSON.stringify(resume, null, 2) + '\n', 'utf8');

console.log(`Generated ${path.relative(explorerDir, mdOutPath)} and ${path.relative(explorerDir, publicJsonOutPath)}`);

// 3. Optionally render PDF when --pdf is passed
if (process.argv.includes('--pdf')) {
  const browserCandidates = [
    process.env.CHROME_BIN,
    '/usr/bin/chromium',
    '/usr/bin/google-chrome',
    '/usr/bin/chromium-browser',
  ].filter(Boolean);
  const browser = browserCandidates.find((b) => fs.existsSync(b));
  if (!browser) {
    console.error('ERROR: No Chromium/Chrome binary found for PDF rendering. Set CHROME_BIN or install chromium.');
    process.exit(1);
  }
  const tmpHtml = path.join(os.tmpdir(), `cimbology-resume-${Date.now()}.html`);
  try {
    fs.writeFileSync(tmpHtml, buildPrintHtml(resume), 'utf8');
    execFileSync(
      browser,
      [
        '--headless=new',
        '--disable-gpu',
        '--no-sandbox',
        '--no-pdf-header-footer',
        `--print-to-pdf=${pdfOutPath}`,
        `file://${tmpHtml}`,
      ],
      { stdio: 'pipe' }
    );
    const sizeKb = (fs.statSync(pdfOutPath).size / 1024).toFixed(1);
    console.log(`Rendered PDF -> ${path.relative(explorerDir, pdfOutPath)} (${sizeKb} KB)`);
  } finally {
    if (fs.existsSync(tmpHtml)) fs.unlinkSync(tmpHtml);
  }
}
