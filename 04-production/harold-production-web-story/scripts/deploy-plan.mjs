// node deploy-plan.mjs --root <项目根>
// 仅从项目配置生成候选路线。登录态、权限、上传与实际回读由受托部署工具处理。
import fs from 'node:fs';
import path from 'node:path';

function parseArgs(argv) {
  const args = { root: process.cwd() };
  for (let i = 2; i < argv.length; i += 1) {
    if (argv[i] === '--root' && argv[i + 1]) args.root = path.resolve(argv[++i]);
    else {
      console.error('Usage: node deploy-plan.mjs [--root <project>]');
      process.exit(2);
    }
  }
  return args;
}

const { root } = parseArgs(process.argv);
const hostingJson = path.join(root, '.openai', 'hosting.json');
const settingsPath = path.join(root, 'settings.json');

function plannedRoute() {
  if (fs.existsSync(hostingJson)) {
    return {
      route: 'a',
      name: 'platform-native (codex-sites)',
      reason: 'found .openai/hosting.json',
      next: 'Check the existing project and intended audience before handing off to the hosting tool.',
    };
  }
  if (!fs.existsSync(settingsPath)) {
    return {
      route: 'b-or-d',
      name: 'no local deploy config detected',
      next: [
        'd. Keep the page local. Preview index.html where available.',
        'b. If sharing is authorized, check that the hosting tool supports the requested audience.',
      ],
    };
  }

  let settings;
  try {
    settings = JSON.parse(fs.readFileSync(settingsPath, 'utf8'));
  } catch {
    console.error('Cannot read settings.json as JSON.');
    process.exit(1);
  }
  if (settings?.profile === 'tencent-cos') {
    return {
      route: 'c',
      name: 'tencent-cos',
      domain: settings.domain || null,
      bucket: settings.bucket || null,
      region: settings.region || null,
      next: 'Confirm the bucket, audience and cache policy with the authorized adapter. Verify the served version and access afterwards.',
    };
  }
  if (settings?.profile === 'vercel') {
    const vercelJson = path.join(root, 'vercel.json');
    let vercelNote = 'no vercel.json';
    if (fs.existsSync(vercelJson)) {
      const content = fs.readFileSync(vercelJson, 'utf8');
      vercelNote = /@vercel\/node@/.test(content)
        ? 'A Node runtime is pinned. Review whether this site needs it.'
        : 'vercel.json present, no pinned runtime detected';
    }
    return {
      route: 'c',
      name: 'vercel',
      project: settings.project || null,
      domain: settings.domain || null,
      vercelJson: vercelNote,
      next: 'Confirm project, environment and audience with the authorized adapter. Verify the served version and access afterwards.',
    };
  }
  return {
    route: 'c-unknown',
    name: 'unsupported profile',
    next: 'Keep the page local. Supported profiles in settings.json are tencent-cos and vercel.',
  };
}

console.log(JSON.stringify({
  root,
  mode: 'plan-only',
  credentials: 'unverified',
  ...plannedRoute(),
}, null, 2));
