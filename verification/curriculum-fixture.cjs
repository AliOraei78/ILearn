const path = require('node:path');
const { execFileSync } = require('node:child_process');

const root = path.resolve(__dirname, '..');
const legacyDirectory = path.resolve(process.env.ILEARN_LEGACY_CURRICULUM || path.join(root, 'artifacts/curriculum-legacy'));
const legacyFile = name => path.join(legacyDirectory, name);

function prepareQaCurriculum(connectionString) {
    const tool = path.join(root, 'deployment/ILearn.ContentTool');
    const env = { ...process.env, ConnectionStrings__ILearn: connectionString };
    const run = (command, stdio) => execFileSync('dotnet', ['run', '--project', tool, '--', command, legacyDirectory], {
        cwd: root, env, stdio, timeout: 120000, windowsHide: true
    });
    try { run('verify-legacy', 'pipe'); }
    catch { run('import-legacy', 'inherit'); }
}

module.exports = { legacyDirectory, legacyFile, prepareQaCurriculum };
