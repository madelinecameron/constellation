const grpc = require('@grpc/grpc-js');
const { ExecutionError } = require('./errors');
const messages = require('./generated/clawband/connector/v1/connector_pb');
const services = require('./generated/clawband/connector/v1/connector_grpc_pb');

const EFFECTS = {
    read: messages.Effect.EFFECT_READ,
    write: messages.Effect.EFFECT_WRITE,
    destructive: messages.Effect.EFFECT_DESTRUCTIVE,
};

// A legacy destructive: true means destructive when effect is unset.
function toProtoEffect(cap) {
    if (cap.effect === undefined) {
        return cap.destructive === true ? messages.Effect.EFFECT_DESTRUCTIVE : messages.Effect.EFFECT_UNSPECIFIED;
    }
    if (!Object.prototype.hasOwnProperty.call(EFFECTS, cap.effect)) {
        throw new Error(`capability ${cap.capabilityId}: effect ${cap.effect} is not one of ${Object.keys(EFFECTS).join(', ')}`);
    }
    return EFFECTS[cap.effect];
}

function toProtoScopeRoles(scopeRoles) {
    return (scopeRoles || []).map(role => {
        const proto = new messages.ScopeRole();
        proto.setName(role.name);
        proto.setLabel(role.label || '');
        proto.setDescription(role.description || '');
        proto.setCaseInsensitive(role.caseInsensitive || false);
        return proto;
    });
}

function toProtoCapabilities(capabilities) {
    return capabilities.map(cap => {
        const proto = new messages.CapabilityDeclaration();
        proto.setCapabilityId(cap.capabilityId);
        proto.setProvider(cap.provider);
        proto.setDescription(cap.description || '');
        proto.setParameterSchemaJson(JSON.stringify(cap.parameterSchema || {}));
        proto.setRequiredScopesList(cap.requiredScopes || []);
        proto.setScopeOptionsList((cap.scopeOptions || []).map(so => {
            const opt = new messages.ScopeOption();
            opt.setScope(so.scope);
            opt.setLabel(so.label);
            opt.setCapabilitiesList(so.capabilities || []);
            opt.setDefault(so.default || false);
            return opt;
        }));
        proto.setEffect(toProtoEffect(cap));
        proto.setUnscoped(cap.unscoped || false);
        return proto;
    });
}

function buildCapabilitiesResponse(capabilities, scopeRoles) {
    const response = new messages.GetCapabilitiesResponse();
    response.setCapabilitiesList(toProtoCapabilities(capabilities));
    response.setScopeRolesList(toProtoScopeRoles(scopeRoles));
    return response;
}

const EFFECT_NAMES = Object.fromEntries(Object.entries(messages.Effect).map(([name, value]) => [value, name]));

function scopeRoleToJson(role) {
    const json = {};
    if (role.getName()) json.name = role.getName();
    if (role.getLabel()) json.label = role.getLabel();
    if (role.getDescription()) json.description = role.getDescription();
    if (role.getCaseInsensitive()) json.caseInsensitive = true;
    return json;
}

function scopeOptionToJson(option) {
    const json = {};
    if (option.getScope()) json.scope = option.getScope();
    if (option.getLabel()) json.label = option.getLabel();
    if (option.getCapabilitiesList().length) json.capabilities = option.getCapabilitiesList();
    if (option.getDefault()) json.default = true;
    return json;
}

function capabilityToJson(cap) {
    const json = {};
    if (cap.getCapabilityId()) json.capabilityId = cap.getCapabilityId();
    if (cap.getProvider()) json.provider = cap.getProvider();
    if (cap.getDescription()) json.description = cap.getDescription();
    if (cap.getParameterSchemaJson()) json.parameterSchemaJson = cap.getParameterSchemaJson();
    if (cap.getTimeoutOverrideMs()) json.timeoutOverrideMs = cap.getTimeoutOverrideMs();
    if (cap.getRequiredScopesList().length) json.requiredScopes = cap.getRequiredScopesList();
    if (cap.getScopeOptionsList().length) {
        json.scopeOptions = cap.getScopeOptionsList().map(scopeOptionToJson);
    }
    if (cap.getEffect()) json.effect = EFFECT_NAMES[cap.getEffect()];
    if (cap.getUnscoped()) json.unscoped = true;
    return json;
}

// Proto3 JSON mapping: lowerCamelCase field names, default values omitted.
function capabilitiesResponseToJson(response) {
    const json = {};
    if (response.getCapabilitiesList().length) {
        json.capabilities = response.getCapabilitiesList().map(capabilityToJson);
    }
    if (response.getScopeRolesList().length) {
        json.scopeRoles = response.getScopeRolesList().map(scopeRoleToJson);
    }
    return json;
}

function createConnectorService(adapter, capabilities, scopeRoles) {
    const capabilitiesResponse = buildCapabilitiesResponse(capabilities, scopeRoles);

    return {
        getCapabilities(call, callback) {
            callback(null, capabilitiesResponse);
        },

        verify(call, callback) {
            // Credential verification is not yet implemented in the JS SDK.
            // Adapters opting into Verify will override this in a future change.
            callback({
                code: grpc.status.UNIMPLEMENTED,
                message: 'Verify is not implemented',
            });
        },

        async execute(call, callback) {
            const request = call.request;
            const token = request.getToken();

            // Backend populates token for OAuth flows and the credentials map
            // for api-key / connect-server flows. Either is sufficient; both
            // can be present (we merge). Refuse only when both are empty.
            const hasToken = !!(token && token.getAccessToken());
            // getCredentialsMap() returns a jspb Map; converted to a plain
            // object for the adapter. Falls back to {} on older stubs that
            // don't have the field — those will simply yield an empty map.
            const credMap = {};
            if (typeof request.getCredentialsMap === 'function') {
                const m = request.getCredentialsMap();
                m.forEach((v, k) => { credMap[k] = v; });
            }

            if (!hasToken && Object.keys(credMap).length === 0) {
                return callback({
                    code: grpc.status.INVALID_ARGUMENT,
                    message: 'missing credentials: neither OAuthToken.access_token nor credentials map were provided',
                });
            }

            let params;
            try {
                params = JSON.parse(request.getParametersJson());
            } catch (e) {
                return callback({
                    code: grpc.status.INVALID_ARGUMENT,
                    message: `invalid parameters: ${e.message}`,
                });
            }

            // Merge: OAuth fields take precedence when set, so existing OAuth
            // adapters keep working unchanged. API-key adapters read the
            // provider-specific keys placed in the map by the backend.
            const credentials = { ...credMap };
            if (hasToken) {
                credentials.accessToken = token.getAccessToken();
                credentials.tokenType = token.getTokenType();
            }

            try {
                const result = await adapter.execute(
                    request.getCapability(), params, credentials
                );
                const response = new messages.ExecuteResponse();
                response.setResultJson(JSON.stringify(result));
                callback(null, response);
            } catch (e) {
                const response = new messages.ExecuteResponse();
                const error = new messages.ExecuteError();

                if (e instanceof ExecutionError) {
                    error.setCode(e.code);
                    error.setMessage(e.errorMessage);
                    error.setRetryable(e.retryable);
                } else {
                    error.setCode('UPSTREAM_ERROR');
                    error.setMessage(e.message);
                    error.setRetryable(false);
                }

                response.setError(error);
                callback(null, response);
            }
        },
    };
}

module.exports = {
    createConnectorService,
    toProtoCapabilities,
    buildCapabilitiesResponse,
    capabilitiesResponseToJson,
};
