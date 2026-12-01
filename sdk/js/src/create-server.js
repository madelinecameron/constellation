const os = require('os');
const grpc = require('@grpc/grpc-js');
const { HealthImplementation } = require('grpc-health-check');
const {
    createConnectorService,
    buildCapabilitiesResponse,
    capabilitiesResponseToJson,
} = require('./server');
const { startRegistration } = require('./registration');
const services = require('./generated/constellation/connector/v1/connector_grpc_pb');

const PRINT_CAPABILITIES_FLAG = '--print-capabilities';

function printCapabilities(capabilities, { stdout = process.stdout, stderr = process.stderr, scopeRoles } = {}) {
    let output;
    try {
        const response = buildCapabilitiesResponse(capabilities, scopeRoles);
        output = JSON.stringify(capabilitiesResponseToJson(response), null, 2) + '\n';
    } catch (e) {
        stderr.write(`failed to build capabilities: ${e.message}\n`);
        return Promise.resolve(1);
    }
    return new Promise((resolve) => {
        stdout.write(output, (err) => {
            if (err) {
                stderr.write(`failed to write capabilities: ${err.message}\n`);
                resolve(1);
            } else {
                resolve(0);
            }
        });
    });
}

async function createServer({ adapter, capabilities, serviceName, tags, ttlSeconds = 30, scopeRoles }) {
    if (process.argv.includes(PRINT_CAPABILITIES_FLAG)) {
        process.exit(await printCapabilities(capabilities, { scopeRoles }));
    }

    const port = process.env.PORT || '50051';

    // Service discovery registration
    let cancel = () => {};
    const discoveryAddr = process.env.DISCOVERY_ADDR;
    if (discoveryAddr && serviceName) {
        const hostname = os.hostname();
        cancel = await startRegistration({
            discoveryAddr,
            serviceName,
            serviceAddr: `${hostname}:${port}`,
            tags: tags || {},
            ttlSeconds,
        });
    }

    // gRPC server
    const server = new grpc.Server();
    server.addService(
        services.ConnectorServiceService,
        createConnectorService(adapter, capabilities, scopeRoles),
    );

    const healthImpl = new HealthImplementation({ '': 'SERVING' });
    healthImpl.addToServer(server);

    server.bindAsync(`0.0.0.0:${port}`, grpc.ServerCredentials.createInsecure(), (err) => {
        if (err) {
            console.error('failed to bind:', err);
            process.exit(1);
        }
        console.log(`${serviceName || 'connector'} listening on :${port}`);
    });

    // Graceful shutdown
    for (const signal of ['SIGTERM', 'SIGINT']) {
        process.on(signal, () => {
            cancel();
            server.tryShutdown(() => process.exit(0));
        });
    }
}

module.exports = { createServer, printCapabilities, PRINT_CAPABILITIES_FLAG };
