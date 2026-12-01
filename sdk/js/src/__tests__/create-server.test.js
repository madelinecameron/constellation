const grpc = require('@grpc/grpc-js');
const messages = require('../generated/constellation/connector/v1/connector_pb');
const services = require('../generated/constellation/connector/v1/connector_grpc_pb');

// createServer binds a full gRPC server. We test it end-to-end.
const { createServer } = require('../create-server');

describe('createServer', () => {
    let originalPort;
    let originalDiscoveryAddr;

    beforeEach(() => {
        originalPort = process.env.PORT;
        originalDiscoveryAddr = process.env.DISCOVERY_ADDR;
        delete process.env.DISCOVERY_ADDR; // Skip registration in tests
    });

    afterEach(() => {
        if (originalPort !== undefined) process.env.PORT = originalPort;
        else delete process.env.PORT;
        if (originalDiscoveryAddr !== undefined) process.env.DISCOVERY_ADDR = originalDiscoveryAddr;
        else delete process.env.DISCOVERY_ADDR;
    });

    it('starts a gRPC server that responds to GetCapabilities and Execute', (done) => {
        // Use a random port
        const testPort = String(50100 + Math.floor(Math.random() * 1000));
        process.env.PORT = testPort;

        const adapter = {
            async execute(capability, params, credentials) {
                return { echo: params.input, cap: capability };
            },
        };

        const capabilities = [{
            capabilityId: 'test.echo',
            provider: 'test',
            description: 'Echo test',
            parameterSchema: { type: 'object' },
            requiredScopes: [],
        }];

        createServer({
            adapter,
            capabilities,
            serviceName: 'connector-test',
        });

        // Give server time to bind
        setTimeout(() => {
            const client = new services.ConnectorServiceClient(
                `127.0.0.1:${testPort}`,
                grpc.credentials.createInsecure(),
            );

            // Test GetCapabilities
            client.getCapabilities(new messages.GetCapabilitiesRequest(), (err, resp) => {
                expect(err).toBeNull();
                const caps = resp.getCapabilitiesList();
                expect(caps).toHaveLength(1);
                expect(caps[0].getCapabilityId()).toBe('test.echo');

                // Test Execute
                const execReq = new messages.ExecuteRequest();
                execReq.setCapability('test.echo');
                execReq.setParametersJson('{"input":"hello"}');
                const token = new messages.OAuthToken();
                token.setAccessToken('test-token');
                token.setTokenType('Bearer');
                execReq.setToken(token);

                client.execute(execReq, (err2, resp2) => {
                    expect(err2).toBeNull();
                    const result = JSON.parse(resp2.getResultJson());
                    expect(result).toEqual({ echo: 'hello', cap: 'test.echo' });

                    client.close();
                    done();
                });
            });
        }, 500);
    }, 10000);
});
