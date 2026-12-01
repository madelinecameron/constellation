const grpc = require('@grpc/grpc-js');
const discovery_messages = require('../generated/constellation/discovery/v1/discovery_pb');
const discovery_services = require('../generated/constellation/discovery/v1/discovery_grpc_pb');

// We test startRegistration by running a real gRPC discovery server in-process.
const { startRegistration } = require('../registration');

describe('startRegistration', () => {
    let server;
    let port;
    let registerCalls;
    let heartbeatCalls;
    let deregisterCalls;

    beforeEach((done) => {
        registerCalls = [];
        heartbeatCalls = [];
        deregisterCalls = [];

        server = new grpc.Server();
        server.addService(discovery_services.DiscoveryServiceService, {
            register(call, callback) {
                registerCalls.push(call.request);
                const resp = new discovery_messages.RegisterResponse();
                resp.setId('inst-1');
                resp.setLeaseId('lease-abc');
                resp.setTtlSeconds(2); // Short TTL for testing
                callback(null, resp);
            },
            heartbeat(call, callback) {
                heartbeatCalls.push(call.request);
                const resp = new discovery_messages.HeartbeatResponse();
                resp.setRenewed(true);
                resp.setTtlSeconds(2);
                callback(null, resp);
            },
            deregister(call, callback) {
                deregisterCalls.push(call.request);
                callback(null, new discovery_messages.DeregisterResponse());
            },
            listServices(call, callback) { callback(null, new discovery_messages.ListServicesResponse()); },
            getService(call, callback) { callback(null, new discovery_messages.GetServiceResponse()); },
            watch(call) { /* streaming, unused */ },
        });

        server.bindAsync('127.0.0.1:0', grpc.ServerCredentials.createInsecure(), (err, assignedPort) => {
            if (err) throw err;
            port = assignedPort;
            done();
        });
    });

    afterEach((done) => {
        server.tryShutdown(() => done());
    });

    it('registers with discovery and returns cancel function', async () => {
        const cancel = await startRegistration({
            discoveryAddr: `127.0.0.1:${port}`,
            serviceName: 'connector-test',
            serviceAddr: 'localhost:50051',
            tags: { provider: 'test', version: '0.1.0' },
            ttlSeconds: 2,
        });

        expect(typeof cancel).toBe('function');
        expect(registerCalls).toHaveLength(1);
        expect(registerCalls[0].getName()).toBe('connector-test');
        expect(registerCalls[0].getAddress()).toBe('localhost:50051');
        expect(registerCalls[0].getTagsMap().get('provider')).toBe('test');

        // Wait for at least one heartbeat (TTL/2 = 1s)
        await new Promise(r => setTimeout(r, 1200));
        expect(heartbeatCalls.length).toBeGreaterThanOrEqual(1);
        expect(heartbeatCalls[0].getLeaseId()).toBe('lease-abc');

        // Cancel should deregister
        cancel();
        // Allow time for the async deregister RPC to reach the server
        await new Promise(r => setTimeout(r, 500));
        expect(deregisterCalls).toHaveLength(1);
        expect(deregisterCalls[0].getLeaseId()).toBe('lease-abc');
    }, 10000);

    it('returns noop on connection failure', async () => {
        const cancel = await startRegistration({
            discoveryAddr: '127.0.0.1:1', // unreachable
            serviceName: 'connector-test',
            serviceAddr: 'localhost:50051',
            tags: {},
            ttlSeconds: 2,
        });

        expect(typeof cancel).toBe('function');
        cancel(); // Should not throw
    }, 10000);
});
