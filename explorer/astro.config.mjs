import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import starlightBlog from 'starlight-blog';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const modelPath = path.resolve(__dirname, '../ontology/cim-model.json');
const model = JSON.parse(fs.readFileSync(modelPath, 'utf8'));

function pkgSlug(pkgId) {
  return `cim/${pkgId.toLowerCase().replace(/\./g, '/')}`;
}

function buildStandardSidebar(standard) {
  const pkgs = model.packages
    .filter((p) => p.standard === standard && p.id !== standard)
    .sort((a, b) => a.id.localeCompare(b.id));

  const groups = new Map();
  for (const pkg of pkgs) {
    const parts = pkg.id.split('.');
    const groupKey = parts.length > 1 ? parts[1] : parts[0];
    if (!groups.has(groupKey)) groups.set(groupKey, []);
    groups.get(groupKey).push(pkg);
  }

  const items = [
    {
      label: `${standard} Overview`,
      slug: `cim/${standard.toLowerCase()}`,
    },
  ];

  for (const [groupName, groupPkgs] of [...groups.entries()].sort((a, b) => a[0].localeCompare(b[0]))) {
    if (groupPkgs.length === 1) {
      const p = groupPkgs[0];
      items.push({
        label: p.id.replace(`${standard}.`, '') + (p.tier === 'Informative' ? ' (Inf)' : ''),
        slug: pkgSlug(p.id),
      });
    } else {
      items.push({
        label: groupName,
        collapsed: true,
        items: groupPkgs.map((p) => ({
          label:
            p.id.replace(`${standard}.${groupName}.`, '').replace(`${standard}.`, '') +
            (p.tier === 'Informative' ? ' (Inf)' : ''),
          slug: pkgSlug(p.id),
        })),
      });
    }
  }

  return items;
}

export default defineConfig({
  site: 'https://cimbology.com',
  trailingSlash: 'always',
  integrations: [
    starlight({
      title: 'CIMBOLOGY',
      description:
        'Independent research on IEC CIM-grounded knowledge graphs, semantic design substrates, OWL 2 ontologies, and verifiable AI for electrical infrastructure.',
      logo: {
        light: './src/assets/CimbologyLogo_transparent.png',
        dark: './src/assets/CimbologyLogo_transparent_dark.png',
        alt: 'CIMBOLOGY',
      },
      pagefind: true,
      customCss: ['./src/styles/custom.css'],
      routeMiddleware: './src/routeData.ts',
      components: {
        Header: './src/components/Header.astro',
        Footer: './src/components/Footer.astro',
      },
      plugins: [
        starlightBlog({
          title: 'Research Blog',
          prefix: 'blog',
          navigation: 'none',
          postCount: 10,
          recentPostCount: 5,
          authors: {
            shawn: {
              name: 'Shawn Weekly',
              title: 'Principal Solution Architect & CIM Researcher',
              picture: '/imgs/headshot.jpg',
              url: 'https://cimbology.com/about/',
            },
          },
        }),
      ],
      head: [
        {
          tag: 'link',
          attrs: {
            rel: 'alternate',
            type: 'text/turtle',
            href: '/ontology/cim100.ttl',
            title: 'CIM100 OWL Ontology (Turtle)',
          },
        },
        {
          tag: 'script',
          attrs: {
            async: true,
            src: 'https://www.googletagmanager.com/gtag/js?id=G-3F4ESRJQSQ',
          },
        },
        {
          tag: 'script',
          content:
            "window.dataLayer = window.dataLayer || []; function gtag(){dataLayer.push(arguments);} gtag('js', new Date()); gtag('config', 'G-3F4ESRJQSQ');",
        },
        {
          tag: 'script',
          attrs: {
            defer: true,
            src: '/vendor/mermaid-init.js',
          },
        },
        {
          tag: 'script',
          attrs: {
            defer: true,
            src: '/vendor/cim-snippet-builder.js',
          },
        },
      ],
      social: [
        { icon: 'linkedin', label: 'LinkedIn', href: 'https://www.linkedin.com/in/shawn-o-weekly' },
        { icon: 'github', label: 'GitHub', href: 'https://github.com/s-o-w' },
        { icon: 'rss', label: 'Blog RSS', href: 'https://cimbology.com/blog/rss.xml' },
      ],
      sidebar: [
        {
          label: 'Research',
          collapsed: false,
          items: [
            { label: 'CIMBOLOGY Graph Architecture', slug: 'research/cimbology-graph' },
            { label: 'Why IEC CIM Matters', slug: 'research/why-cim-matters' },
            { label: 'CIMBOLOGY GraphRAG Research', slug: 'research/cimbology-graphrag' },
            { label: 'dotTC57 Open-Source Library', slug: 'research/dottc57' },
            { label: 'ask-cim Open-Source Skill', slug: 'research/ask-cim' },
            { label: 'CIM-Bench v1 Evaluation', slug: 'research/cim-bench' },
            { label: 'CIM Across the Utility Lifecycle', slug: 'research/cim-across-the-grid' },
            { label: 'CIM100 Modeling Patterns', slug: 'research/cim-patterns' },
            { label: 'SPARQL 1.1 & JSON-LD Cookbook', slug: 'research/cim-sparql-cookbook' },
            { label: 'Graph-Grounded AI', slug: 'research/ai-and-engineering' },
            { label: 'Timeline', slug: 'research/timeline', attrs: { class: 'cimbology-sidebar-sep' } },
            { label: 'About Shawn Weekly', slug: 'about' },
            { label: 'Resume / CV', slug: 'about/resume' },
          ],
        },
        {
          label: 'CIM100 Explorer',
          collapsed: false,
          items: [
            { label: 'Explorer Overview & Downloads', slug: 'cim' },
            {
              label: 'IEC 61970 (Transmission / EMS)',
              collapsed: true,
              items: buildStandardSidebar('IEC61970'),
            },
            {
              label: 'IEC 61968 (Distribution / Assets)',
              collapsed: true,
              items: buildStandardSidebar('IEC61968'),
            },
          ],
        },
      ],
    }),
  ],
});
