#!/usr/bin/env node
/**
 * ArXiv Watcher - Automated Literature Monitoring
 *
 * Queries ArXiv API for recent papers in relevant categories
 * and logs findings to RESEARCH_LOG.md
 *
 * Usage: node arxiv-watcher.js [category]
 * Categories: cs.AI, cs.LG, stat.ML, cs.CL, cs.CV
 */

const https = require('https');
const fs = require('fs');
const path = require('path');

// Configuration
const CONFIG = {
  // ArXiv categories to monitor
  categories: ['cs.AI', 'cs.LG', 'stat.ML', 'cs.CL', 'cs.CV'],

  // Number of recent papers to fetch
  maxResults: 20,

  // Search query (can be customized)
  searchQuery: '',

  // Output file
  researchLogPath: path.join(__dirname, '../../RESEARCH_LOG.md'),

  // State file for tracking last run
  statePath: path.join(__dirname, '.arxiv-state.json'),

  // Keywords to filter papers (relevance scoring)
  keywords: [
    'transformer', 'attention', 'llm', 'language model',
    'diffusion', 'generative', 'reinforcement learning',
    'multi-agent', 'federated learning', 'graph neural',
    'embodied ai', 'robotics', 'reasoning', 'planning'
  ]
};

/**
 * Fetch papers from ArXiv API
 */
function fetchArXiv(category, maxResults = CONFIG.maxResults) {
  return new Promise((resolve, reject) => {
    const query = category ? `cat:${category}` : 'all';
    const url = `https://export.arxiv.org/api/query?search_query=${encodeURIComponent(query)}&start=0&max_results=${maxResults}&sortBy=submittedDate&sortOrder=descending`;

    https.get(url, (res) => {
      let data = '';

      res.on('data', (chunk) => {
        data += chunk;
      });

      res.on('end', () => {
        try {
          // Parse ArXiv API response (Atom format)
          const papers = parseArXivResponse(data);
          resolve(papers);
        } catch (error) {
          reject(error);
        }
      });
    }).on('error', (error) => {
      reject(error);
    });
  });
}

/**
 * Parse ArXiv API XML response
 */
function parseArXivResponse(xmlString) {
  const papers = [];

  // Simple regex-based parsing (for production, use xml2js)
  const entryPattern = /<entry>([\s\S]*?)<\/entry>/g;
  let match;

  while ((match = entryPattern.exec(xmlString)) !== null) {
    const entry = match[1];

    const idMatch = entry.match(/<id>(.*?)<\/id>/);
    const titleMatch = entry.match(/<title>(.*?)<\/title>/);
    const summaryMatch = entry.match(/<summary>(.*?)<\/summary>/);
    const publishedMatch = entry.match(/<published>(.*?)<\/published>/);
    const authorMatch = entry.match(/<name>(.*?)<\/name>/);
    const arxivIdMatch = idMatch ? idMatch[1].match(/arxiv\.org\/abs\/(\d+\.\d+)/) : null;

    if (titleMatch && arxivIdMatch) {
      papers.push({
        id: arxivIdMatch[1],
        title: titleMatch[1].trim(),
        summary: summaryMatch ? summaryMatch[1].trim() : '',
        published: publishedMatch ? publishedMatch[1] : '',
        authors: authorMatch ? authorMatch[1] : 'Unknown',
        url: `https://arxiv.org/abs/${arxivIdMatch[1]}`
      });
    }
  }

  return papers;
}

/**
 * Calculate relevance score for a paper
 */
function calculateRelevance(paper) {
  const text = (paper.title + ' ' + paper.summary).toLowerCase();
  let score = 0;

  CONFIG.keywords.forEach(keyword => {
    if (text.includes(keyword.toLowerCase())) {
      score += 1;
    }
  });

  return score;
}

/**
 * Format paper for RESEARCH_LOG.md
 */
function formatPaperForLog(paper, relevance) {
  const date = new Date(paper.published).toISOString().split('T')[0];

  return `
## [${date}] ${paper.title}
**Authors:** ${paper.authors}
**Venue:** ArXiv Preprint
**ArXiv ID:** [arXiv:${paper.id}](${paper.url})
**Relevance Score:** ${relevance}/10

### Key Contributions
*Paper summary pending detailed review*

### Methodology
*Pending detailed review*

### Limitations
*Pending detailed review*

### Cross-Reference
*To be added after review*

---
`;
}

/**
 * Append to RESEARCH_LOG.md
 */
function appendToResearchLog(formattedPapers) {
  const logPath = CONFIG.researchLogPath;

  // Create RESEARCH_LOG.md if it doesn't exist
  if (!fs.existsSync(logPath)) {
    fs.writeFileSync(logPath, `# Research Log - Literature Review

**Purpose:** Chronological log of papers reviewed and findings

---

## Papers Added: ${new Date().toISOString().split('T')[0]}

*This log is automatically maintained by arxiv-watcher.js*

---
`);
  }

  // Append new papers
  fs.appendFileSync(logPath, formattedPapers.join('\n'));

  return formattedPapers.length;
}

/**
 * Save state (last run time, seen papers)
 */
function saveState(papers) {
  const state = {
    lastRun: new Date().toISOString(),
    papersSeen: papers.map(p => p.id)
  };

  fs.writeFileSync(CONFIG.statePath, JSON.stringify(state, null, 2));
}

/**
 * Load state
 */
function loadState() {
  if (fs.existsSync(CONFIG.statePath)) {
    return JSON.parse(fs.readFileSync(CONFIG.statePath, 'utf8'));
  }
  return { lastRun: null, papersSeen: [] };
}

/**
 * Main execution
 */
async function main() {
  const args = process.argv.slice(2);
  const categoryFilter = args[0] || null;

  console.log('🔍 ArXiv Watcher - Literature Monitoring');
  console.log('=========================================\n');

  const state = loadState();
  console.log(`Last run: ${state.lastRun || 'Never'}`);

  const categories = categoryFilter ? [categoryFilter] : CONFIG.categories;
  console.log(`Monitoring categories: ${categories.join(', ')}`);
  console.log(`Fetching ${CONFIG.maxResults} recent papers per category...\n`);

  const allPapers = [];
  let totalFetched = 0;

  for (const category of categories) {
    try {
      console.log(`Fetching ${category}...`);
      const papers = await fetchArXiv(category, CONFIG.maxResults);
      totalFetched += papers.length;

      // Filter out already seen papers
      const newPapers = papers.filter(p => !state.papersSeen.includes(p.id));

      // Calculate relevance and filter
      const relevantPapers = newPapers
        .map(p => ({
          ...p,
          relevance: calculateRelevance(p)
        }))
        .filter(p => p.relevance >= 1); // Only papers with at least 1 keyword match

      allPapers.push(...relevantPapers);
      console.log(`  Found ${papers.length} papers, ${newPapers.length} new, ${relevantPapers.length} relevant`);
    } catch (error) {
      console.error(`  Error fetching ${category}:`, error.message);
    }
  }

  console.log(`\nTotal: ${totalFetched} papers fetched, ${allPapers.length} new relevant papers`);

  if (allPapers.length > 0) {
    // Sort by relevance
    allPapers.sort((a, b) => b.relevance - a.relevance);

    // Format for log
    const formattedPapers = allPapers.map(p => formatPaperForLog(p, p.relevance));

    // Append to RESEARCH_LOG.md
    const added = appendToResearchLog(formattedPapers);

    // Save state
    saveState(allPapers);

    console.log(`\n✅ Added ${added} papers to RESEARCH_LOG.md`);
    console.log(`\nTop ${Math.min(5, allPapers.length)} most relevant papers:`);
    allPapers.slice(0, 5).forEach((p, i) => {
      console.log(`  ${i + 1}. [${p.relevance}/10] ${p.title.substring(0, 80)}...`);
      console.log(`     ${p.url}`);
    });

    // Check for highly relevant papers (score >= 5)
    const highlyRelevant = allPapers.filter(p => p.relevance >= 5);
    if (highlyRelevant.length > 0) {
      console.log(`\n⚠️  ${highlyRelevant.length} highly relevant papers found - review recommended!`);
    }
  } else {
    console.log('\n✅ No new relevant papers found');
    saveState([]);
  }

  console.log('\nNext run: Schedule via cron or manually run this script');
}

// Run
if (require.main === module) {
  main().catch(error => {
    console.error('Error:', error);
    process.exit(1);
  });
}

module.exports = { fetchArXiv, calculateRelevance };
