const fs   = require('fs');
const path = require('path');

const SRC  = __dirname;
const DIST = path.join(__dirname, 'dist');

// Files to copy — paths relative to frontend/
const FILES = [
  'index.html',
  'favicon.svg',
  'css/style.css',
  'js/config.js',
  'js/main.js',
];

// Clean and recreate dist/
if (fs.existsSync(DIST)) fs.rmSync(DIST, { recursive: true });
fs.mkdirSync(DIST);

for (const file of FILES) {
  const src  = path.join(SRC, file);
  const dest = path.join(DIST, file);

  // Ensure destination subdirectory exists
  fs.mkdirSync(path.dirname(dest), { recursive: true });

  if (fs.existsSync(src)) {
    fs.copyFileSync(src, dest);
    console.log(`  copied: ${file}`);
  } else {
    console.warn(`  skipped (not found): ${file}`);
  }
}

console.log('\nBuild complete → dist/');
