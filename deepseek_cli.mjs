import { createRequire } from 'node:module';
// Use the official CLI's own credential parser. Keep credentials inside the child process.
import { readFileSync } from 'node:fs';
import { homedir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';
import { spawnSync } from 'node:child_process';

const cli = join(process.env.APPDATA, 'npm/node_modules/@deepseek-ai/dsh');
const home = process.env.DSH_HOME || join(homedir(), '.dsh');
const file = join(home, '.credentials.yaml');
const provider = join(cli, 'node_modules/@deepseek-ai/dsh-credentials-local/lib/index.js');
const { parseCredentialsDocument } = await import(pathToFileURL(provider));
const apiKey = process.env.DEEPSEEK_API_KEY || parseCredentialsDocument(readFileSync(file, 'utf8'),file).refs.get('DEEPSEEK_API_KEY');
if (!apiKey) throw new Error('DeepSeek CLI not configured');
const work = process.cwd();
const { mkdirSync } = await import('node:fs');
const sandbox = join(work, 'empty');
mkdirSync(sandbox);
// A disposable CLI profile with no filesystem, shell, delegation or web tools.
const { writeFileSync } = await import('node:fs');
const profile = join(work, '.dsh', 'profiles', 'headless');
mkdirSync(profile, {recursive:true});
const disabled = 'agent-instructions session-title-llm tool-plugin-manager tool-working-directory tool-bash tool-pwsh tool-jobs tool-fs tool-fs-search skill-filesystem tool-skill tool-subagent-control tool-subagent-list-agents tool-subagent tool-subagent-fork tool-workflow tool-todo tool-goal tool-web mcp-resources'.split(' ');
writeFileSync(join(profile,'cordis.patch.yml'), JSON.stringify(disabled.map(id => ({id,disabled:true}))));
const child = spawnSync(process.execPath, [
    ...Array.from({length:8},(_,i) => '--allow-fs-read=' + join(work, '../'.repeat(i+1),'package.json')),
    '--allow-fs-read=' + join(process.env.SystemRoot,'System32/WindowsPowerShell/v1.0/powershell.exe'),
    '--allow-fs-read=' + work + '*',
    // The CLI probes parent directories. Model their metadata inside the sandbox
    // without granting read access to any parent or its contents.
    '--import=data:text/javascript,' + encodeURIComponent(`import fs from 'node:fs';
    import {resolve, relative, isAbsolute} from 'node:path';
    import {syncBuiltinESMExports} from 'node:module';
    const stat = fs.promises.stat;
    fs.promises.stat = async (path, opts) => {
        if(typeof path === 'string') {
            const rel = relative(resolve(path[2]==='?' ? path.slice(4) : path), process.cwd());
            if (rel && !rel.startsWith('..') && !isAbsolute(rel)) return stat(process.cwd(),opts);
        }
        return stat(path, opts);
    };
    syncBuiltinESMExports();`),
    '--allow-fs-read=' + process.execPath,
    '--allow-fs-read=' + join(process.env.SystemRoot,'System32/drivers/etc/hosts'),
    '--allow-fs-read=' + join(process.env.SystemRoot,'System32/WindowsPowerShell/v1.0/pwsh.exe'),
    '--allow-fs-read=C:/Program Files/PowerShell/7/pwsh.exe',
    '--permission', '--allow-addons',
    ...[cli, work].flatMap(root => createRequire(join(root,'package.json')).resolve.paths('bufferutil'))
        .map(p => '--allow-fs-read=' + join(p, '*')), '--allow-fs-read=' + cli, '--allow-fs-read=' + work,
    '--allow-fs-write=' + work,
    join(cli,'lib/bin.js'), 'headless', '-'], {
    env: { PATH:join(process.env.SystemRoot,'System32/WindowsPowerShell/v1.0'), SystemRoot:process.env.SystemRoot, USERPROFILE:work, TEMP:work, TMP:work, DSH_HOME:join(work,".dsh"), DEEPSEEK_API_KEY: apiKey },
    cwd:sandbox, stdio:'inherit',
});
process.exitCode = child.status ?? 1;
