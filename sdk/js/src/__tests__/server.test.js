const grpc = require('@grpc/grpc-js');
const {
    createConnectorService,
    toProtoCapabilities,
    buildCapabilitiesResponse,
    capabilitiesResponseToJson,
} = require('../server');
const { ExecutionError, ErrorCodes } = require('../errors');
const messages = require('../generated/constellation/connector/v1/connector_pb');

describe('toProtoCapabilities', () => {
    it('converts plain objects to proto messages', () => {
        const caps = [{
            capabilityId: 'test.read',
            provider: 'test',
            description: 'Read data',
            parameterSchema: { type: 'object' },
            requiredScopes: ['read'],
            scopeOptions: [{
                scope: 'read',
                label: 'Read access',
                capabilities: ['test.read'],
                default: true,
            }],
        }];

        const protos = toProtoCapabilities(caps);

        expect(protos).toHaveLength(1);
        expect(protos[0].getCapabilityId()).toBe('test.read');
        expect(protos[0].getProvider()).toBe('test');
        expect(protos[0].getDescription()).toBe('Read data');
        expect(protos[0].getParameterSchemaJson()).toBe('{"type":"object"}');
        expect(protos[0].getRequiredScopesList()).toEqual(['read']);

        const opts = protos[0].getScopeOptionsList();
        expect(opts).toHaveLength(1);
        expect(opts[0].getScope()).toBe('read');
        expect(opts[0].getLabel()).toBe('Read access');
        expect(opts[0].getCapabilitiesList()).toEqual(['test.read']);
        expect(opts[0].getDefault()).toBe(true);
    });

    it('handles missing optional fields', () => {
        const caps = [{
            capabilityId: 'test.write',
            provider: 'test',
        }];

        const protos = toProtoCapabilities(caps);

        expect(protos[0].getDescription()).toBe('');
        expect(protos[0].getParameterSchemaJson()).toBe('{}');
        expect(protos[0].getRequiredScopesList()).toEqual([]);
        expect(protos[0].getScopeOptionsList()).toEqual([]);
    });
});

describe('capabilitiesResponseToJson', () => {
    it('encodes with proto3 JSON field names', () => {
        const response = buildCapabilitiesResponse([{
            capabilityId: 'test.read',
            provider: 'test',
            description: 'Read data',
            parameterSchema: { type: 'object' },
            requiredScopes: ['read'],
            scopeOptions: [{
                scope: 'read',
                label: 'Read access',
                capabilities: ['test.read'],
                default: true,
            }],
        }]);

        expect(capabilitiesResponseToJson(response)).toEqual({
            capabilities: [{
                capabilityId: 'test.read',
                provider: 'test',
                description: 'Read data',
                parameterSchemaJson: '{"type":"object"}',
                requiredScopes: ['read'],
                scopeOptions: [{
                    scope: 'read',
                    label: 'Read access',
                    capabilities: ['test.read'],
                    default: true,
                }],
            }],
        });
    });

    it('omits default values', () => {
        const response = buildCapabilitiesResponse([{ capabilityId: 'test.write', provider: 'test' }]);

        expect(capabilitiesResponseToJson(response)).toEqual({
            capabilities: [{
                capabilityId: 'test.write',
                provider: 'test',
                parameterSchemaJson: '{}',
            }],
        });
    });

    it('encodes an empty response as an empty object', () => {
        expect(capabilitiesResponseToJson(buildCapabilitiesResponse([]))).toEqual({});
    });
});

describe('createConnectorService', () => {
    const capabilities = [{
        capabilityId: 'test.read',
        provider: 'test',
        description: 'Test',
        parameterSchema: {},
        requiredScopes: [],
    }];

    function makeExecuteCall(capability, paramsJson, accessToken) {
        const request = new messages.ExecuteRequest();
        request.setCapability(capability);
        request.setParametersJson(paramsJson);
        if (accessToken) {
            const token = new messages.OAuthToken();
            token.setAccessToken(accessToken);
            token.setTokenType('Bearer');
            request.setToken(token);
        }
        return { request };
    }

    describe('getCapabilities', () => {
        it('returns declared capabilities', (done) => {
            const adapter = { execute: jest.fn() };
            const service = createConnectorService(adapter, capabilities);

            service.getCapabilities({}, (err, response) => {
                expect(err).toBeNull();
                const caps = response.getCapabilitiesList();
                expect(caps).toHaveLength(1);
                expect(caps[0].getCapabilityId()).toBe('test.read');
                done();
            });
        });

        it('matches buildCapabilitiesResponse', (done) => {
            const service = createConnectorService({ execute: jest.fn() }, capabilities);

            service.getCapabilities({}, (err, response) => {
                expect(err).toBeNull();
                expect(response.serializeBinary())
                    .toEqual(buildCapabilitiesResponse(capabilities).serializeBinary());
                done();
            });
        });
    });

    describe('execute', () => {
        it('calls adapter and returns JSON result', (done) => {
            const adapter = {
                execute: jest.fn().mockResolvedValue({ items: [1, 2, 3] }),
            };
            const service = createConnectorService(adapter, capabilities);
            const call = makeExecuteCall('test.read', '{"q":"hello"}', 'tok123');

            service.execute(call, (err, response) => {
                expect(err).toBeNull();
                expect(adapter.execute).toHaveBeenCalledWith(
                    'test.read',
                    { q: 'hello' },
                    { accessToken: 'tok123', tokenType: 'Bearer' },
                );
                expect(JSON.parse(response.getResultJson())).toEqual({ items: [1, 2, 3] });
                expect(response.getError()).toBeUndefined();
                done();
            });
        });

        it('rejects missing token', (done) => {
            const adapter = { execute: jest.fn() };
            const service = createConnectorService(adapter, capabilities);
            const call = makeExecuteCall('test.read', '{}', null);

            service.execute(call, (err) => {
                expect(err.code).toBe(grpc.status.INVALID_ARGUMENT);
                expect(err.message).toMatch(/^missing credentials/);
                done();
            });
        });

        it('rejects invalid JSON parameters', (done) => {
            const adapter = { execute: jest.fn() };
            const service = createConnectorService(adapter, capabilities);
            const call = makeExecuteCall('test.read', 'not-json', 'tok');

            service.execute(call, (err) => {
                expect(err.code).toBe(grpc.status.INVALID_ARGUMENT);
                expect(err.message).toMatch(/invalid parameters/);
                done();
            });
        });

        it('maps ExecutionError to proto error', (done) => {
            const adapter = {
                execute: jest.fn().mockRejectedValue(
                    new ExecutionError(ErrorCodes.RATE_LIMITED, 'too fast', true)
                ),
            };
            const service = createConnectorService(adapter, capabilities);
            const call = makeExecuteCall('test.read', '{}', 'tok');

            service.execute(call, (err, response) => {
                expect(err).toBeNull();
                const execErr = response.getError();
                expect(execErr.getCode()).toBe('RATE_LIMITED');
                expect(execErr.getMessage()).toBe('too fast');
                expect(execErr.getRetryable()).toBe(true);
                done();
            });
        });

        it('maps unknown errors as UPSTREAM_ERROR', (done) => {
            const adapter = {
                execute: jest.fn().mockRejectedValue(new Error('network failure')),
            };
            const service = createConnectorService(adapter, capabilities);
            const call = makeExecuteCall('test.read', '{}', 'tok');

            service.execute(call, (err, response) => {
                expect(err).toBeNull();
                const execErr = response.getError();
                expect(execErr.getCode()).toBe('UPSTREAM_ERROR');
                expect(execErr.getMessage()).toBe('network failure');
                expect(execErr.getRetryable()).toBe(false);
                done();
            });
        });
    });
});

describe('buildCapabilitiesResponse validation', () => {
    const roles = [{ name: 'account' }];

    function cap(extra = {}) {
        return {
            capabilityId: 'test.op',
            provider: 'test',
            parameterSchema: {
                type: 'object',
                properties: { owner: { type: 'string', 'x-scope': 'account' } },
            },
            ...extra,
        };
    }

    function withProps(properties, extra = {}) {
        return cap({ parameterSchema: { type: 'object', properties }, ...extra });
    }

    it('accepts declared scopes', () => {
        const response = buildCapabilitiesResponse([cap({ effect: 'read' })], roles);
        expect(response.getScopeRolesList()[0].getName()).toBe('account');
    });

    it('rejects an effect that contradicts destructive: true', () => {
        expect(() => buildCapabilitiesResponse([cap({ effect: 'write', destructive: true })], roles))
            .toThrow('marked destructive');
        expect(() => buildCapabilitiesResponse([cap({ effect: 'destructive', destructive: true })], roles))
            .not.toThrow();
    });

    it('rejects an x-scope naming an undeclared role', () => {
        expect(() => buildCapabilitiesResponse([cap()])).toThrow('undeclared scope role account');
    });

    it('rejects unnamed or duplicate roles', () => {
        expect(() => buildCapabilitiesResponse([cap()], [{ label: 'x' }])).toThrow('has no name');
        expect(() => buildCapabilitiesResponse([cap()], [...roles, ...roles])).toThrow('more than once');
    });

    it('rejects scopeRoles that is not an array of objects', () => {
        expect(() => buildCapabilitiesResponse([cap()], { name: 'account' })).toThrow('array of objects');
        expect(() => buildCapabilitiesResponse([cap()], ['account'])).toThrow('array of objects');
    });

    it('rejects unscoped together with x-scope', () => {
        expect(() => buildCapabilitiesResponse([cap({ unscoped: true })], roles))
            .toThrow('unscoped but has x-scope on owner');
        expect(() => buildCapabilitiesResponse([cap({ unscoped: 'yes' })], roles))
            .toThrow('unscoped must be a boolean');
    });

    it('rejects x-scope on a nested property', () => {
        const props = {
            filter: {
                type: 'object',
                properties: { owner: { type: 'string', 'x-scope': 'account' } },
            },
        };
        expect(() => buildCapabilitiesResponse([withProps(props)], roles))
            .toThrow('properties.filter.properties.owner');
    });

    it('rejects x-scope on array items', () => {
        const props = { owners: { type: 'array', items: { type: 'string', 'x-scope': 'account' } } };
        expect(() => buildCapabilitiesResponse([withProps(props)], roles))
            .toThrow('not on a top-level property');
    });

    it('rejects x-scope on a non-string property', () => {
        const props = { owner: { type: 'integer', 'x-scope': 'account' } };
        expect(() => buildCapabilitiesResponse([withProps(props)], roles))
            .toThrow('needs a string property');
    });

    it('rejects a non-string x-scope value', () => {
        const props = { owner: { type: 'string', 'x-scope': ['account'] } };
        expect(() => buildCapabilitiesResponse([withProps(props)], roles))
            .toThrow('must be a role name');
    });

    it('allows a parameter named x-scope', () => {
        const props = { 'x-scope': { type: 'string' } };
        expect(() => buildCapabilitiesResponse([withProps(props)], roles)).not.toThrow();
    });

    it('validates when creating the service', () => {
        expect(() => createConnectorService({ execute: jest.fn() }, [cap()])).toThrow('undeclared');
    });
});
