const path = require('path');
const { spawnSync } = require('child_process');
const { Writable } = require('stream');
const { printCapabilities } = require('../create-server');

const fixture = path.join(__dirname, '..', '__fixtures__', 'print-capabilities-connector.js');

function runFixture(env = {}) {
    return spawnSync(process.execPath, [fixture, '--print-capabilities'], {
        encoding: 'utf8',
        timeout: 5000,
        env: {
            ...process.env,
            PORT: '1',
            DISCOVERY_ADDR: '127.0.0.1:1',
            ...env,
        },
    });
}

function collector() {
    const chunks = [];
    const stream = new Writable({
        write(chunk, enc, cb) {
            chunks.push(chunk.toString());
            cb();
        },
    });
    stream.text = () => chunks.join('');
    return stream;
}

describe('--print-capabilities', () => {
    it('prints capabilities as protobuf JSON and exits 0 without serving or registering', () => {
        const result = runFixture();

        expect(result.error).toBeUndefined();
        expect(result.stderr).toBe('');
        expect(result.status).toBe(0);
        expect(JSON.parse(result.stdout)).toEqual({
            capabilities: [{
                capabilityId: 'test.echo',
                provider: 'test',
                description: 'Echo test',
                parameterSchemaJson: '{"type":"object"}',
                requiredScopes: ['echo'],
                scopeOptions: [{
                    scope: 'echo',
                    label: 'Echo',
                    capabilities: ['test.echo'],
                    default: true,
                }],
            }],
        });
    });

    it('exits non-zero with the error on stderr when capabilities cannot be built', () => {
        const result = runFixture({ BROKEN_SCHEMA: '1' });

        expect(result.error).toBeUndefined();
        expect(result.status).not.toBe(0);
        expect(result.stdout).toBe('');
        expect(result.stderr).toMatch(/failed to build capabilities: .*circular/i);
    });
});

describe('printCapabilities', () => {
    it('resolves 0 after writing the JSON', async () => {
        const stdout = collector();
        const stderr = collector();

        const code = await printCapabilities([{ capabilityId: 'a.b', provider: 'a' }], { stdout, stderr });

        expect(code).toBe(0);
        expect(stderr.text()).toBe('');
        expect(JSON.parse(stdout.text())).toEqual({
            capabilities: [{ capabilityId: 'a.b', provider: 'a', parameterSchemaJson: '{}' }],
        });
    });

    it('includes effect, unscoped and scope roles', async () => {
        const stdout = collector();
        const stderr = collector();
        const caps = [
            { capabilityId: 'a.read', provider: 'a', effect: 'read', unscoped: true },
            { capabilityId: 'a.drop', provider: 'a', destructive: true },
        ];
        const scopeRoles = [{ name: 'account', label: 'Account', caseInsensitive: true }];

        const code = await printCapabilities(caps, { stdout, stderr, scopeRoles });

        expect(code).toBe(0);
        expect(JSON.parse(stdout.text())).toEqual({
            capabilities: [
                { capabilityId: 'a.read', provider: 'a', parameterSchemaJson: '{}', effect: 'EFFECT_READ', unscoped: true },
                { capabilityId: 'a.drop', provider: 'a', parameterSchemaJson: '{}', effect: 'EFFECT_DESTRUCTIVE' },
            ],
            scopeRoles: [{ name: 'account', label: 'Account', caseInsensitive: true }],
        });
    });

    it('resolves 1 for an unknown effect', async () => {
        const stdout = collector();
        const stderr = collector();

        const code = await printCapabilities([{ capabilityId: 'a.b', provider: 'a', effect: 'delete' }], { stdout, stderr });

        expect(code).toBe(1);
        expect(stderr.text()).toMatch(/effect delete/);
    });

    it('resolves 1 when stdout fails', async () => {
        const stdout = new Writable({
            write(chunk, enc, cb) {
                cb(new Error('broken pipe'));
            },
        });
        stdout.on('error', () => {});
        const stderr = collector();

        const code = await printCapabilities([], { stdout, stderr });

        expect(code).toBe(1);
        expect(stderr.text()).toMatch(/failed to write capabilities: broken pipe/);
    });
});
