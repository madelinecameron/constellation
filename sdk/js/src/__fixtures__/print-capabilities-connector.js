const { createServer } = require('../create-server');

const capabilities = [{
    capabilityId: 'test.echo',
    provider: 'test',
    description: 'Echo test',
    parameterSchema: { type: 'object' },
    requiredScopes: ['echo'],
    scopeOptions: [{ scope: 'echo', label: 'Echo', capabilities: ['test.echo'], default: true }],
}];

if (process.env.BROKEN_SCHEMA) {
    capabilities[0].parameterSchema = {};
    capabilities[0].parameterSchema.self = capabilities[0].parameterSchema;
}

createServer({
    adapter: {
        async execute() {
            throw new Error('execute must not be called');
        },
    },
    capabilities,
    serviceName: 'connector-test',
});
