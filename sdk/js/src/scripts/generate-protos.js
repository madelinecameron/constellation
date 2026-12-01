#!/usr/bin/env node
const { execSync } = require('child_process');
const path = require('path');

const pkgRoot = path.resolve(__dirname, '..');
const repoRoot = path.resolve(pkgRoot, '..');
// The canonical .proto files live in the constellation repo, which sits beside
// this repo in the workspace. Override with PROTO_ROOT for non-default layouts.
const protoRoot = process.env.PROTO_ROOT
    ? path.resolve(process.env.PROTO_ROOT)
    : path.resolve(repoRoot, '..', 'constellation', 'proto');
const outDir = path.join(pkgRoot, 'generated');

if (!require('fs').existsSync(protoRoot)) {
    console.error(`Proto root not found: ${protoRoot}`);
    console.error('Set PROTO_ROOT to the directory containing constellation/connector/v1/connector.proto.');
    process.exit(1);
}

const grpcTools = path.join(pkgRoot, 'node_modules', '.bin', 'grpc_tools_node_protoc');
const pluginPath = path.join(pkgRoot, 'node_modules', '.bin', 'grpc_tools_node_protoc_plugin');

const protos = [
    'constellation/connector/v1/connector.proto',
    'constellation/discovery/v1/discovery.proto',
];

for (const proto of protos) {
    const cmd = [
        grpcTools,
        `--js_out=import_style=commonjs,binary:${outDir}`,
        `--grpc_out=grpc_js:${outDir}`,
        `-I${protoRoot}`,
        path.join(protoRoot, proto),
    ].join(' ');

    console.log(`Generating: ${proto}`);
    execSync(cmd, { stdio: 'inherit' });
}

console.log('Proto generation complete.');
