const grpc = require('@grpc/grpc-js');
const discovery_messages = require('./generated/constellation/discovery/v1/discovery_pb');
const discovery_services = require('./generated/constellation/discovery/v1/discovery_grpc_pb');

async function startRegistration({ discoveryAddr, serviceName, serviceAddr, tags, ttlSeconds = 30 }) {
    const noop = () => {};
    let client;

    try {
        client = new discovery_services.DiscoveryServiceClient(
            discoveryAddr, grpc.credentials.createInsecure()
        );

        const req = new discovery_messages.RegisterRequest();
        req.setName(serviceName);
        req.setAddress(serviceAddr);
        req.setTtlSeconds(ttlSeconds);
        Object.entries(tags).forEach(([k, v]) => req.getTagsMap().set(k, v));

        const resp = await new Promise((resolve, reject) => {
            client.register(req, (err, resp) => err ? reject(err) : resolve(resp));
        });

        const leaseId = resp.getLeaseId();
        const interval = (resp.getTtlSeconds() / 2) * 1000;

        const timer = setInterval(() => {
            const hb = new discovery_messages.HeartbeatRequest();
            hb.setLeaseId(leaseId);
            client.heartbeat(hb, (err) => {
                if (err) console.warn('heartbeat failed:', err.message);
            });
        }, interval);

        return () => {
            clearInterval(timer);
            const dereg = new discovery_messages.DeregisterRequest();
            dereg.setLeaseId(leaseId);
            client.deregister(dereg, () => {
                client.close();
            });
        };
    } catch (e) {
        console.warn('service registration failed:', e.message);
        if (client) client.close();
        return noop;
    }
}

module.exports = { startRegistration };
