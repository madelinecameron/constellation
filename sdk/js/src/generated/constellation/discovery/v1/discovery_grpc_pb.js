// GENERATED CODE -- DO NOT EDIT!

'use strict';
var grpc = require('@grpc/grpc-js');
var constellation_discovery_v1_discovery_pb = require('../../../constellation/discovery/v1/discovery_pb.js');

function serialize_constellation_discovery_v1_DeregisterRequest(arg) {
  if (!(arg instanceof constellation_discovery_v1_discovery_pb.DeregisterRequest)) {
    throw new Error('Expected argument of type constellation.discovery.v1.DeregisterRequest');
  }
  return Buffer.from(arg.serializeBinary());
}

function deserialize_constellation_discovery_v1_DeregisterRequest(buffer_arg) {
  return constellation_discovery_v1_discovery_pb.DeregisterRequest.deserializeBinary(new Uint8Array(buffer_arg));
}

function serialize_constellation_discovery_v1_DeregisterResponse(arg) {
  if (!(arg instanceof constellation_discovery_v1_discovery_pb.DeregisterResponse)) {
    throw new Error('Expected argument of type constellation.discovery.v1.DeregisterResponse');
  }
  return Buffer.from(arg.serializeBinary());
}

function deserialize_constellation_discovery_v1_DeregisterResponse(buffer_arg) {
  return constellation_discovery_v1_discovery_pb.DeregisterResponse.deserializeBinary(new Uint8Array(buffer_arg));
}

function serialize_constellation_discovery_v1_GetServiceRequest(arg) {
  if (!(arg instanceof constellation_discovery_v1_discovery_pb.GetServiceRequest)) {
    throw new Error('Expected argument of type constellation.discovery.v1.GetServiceRequest');
  }
  return Buffer.from(arg.serializeBinary());
}

function deserialize_constellation_discovery_v1_GetServiceRequest(buffer_arg) {
  return constellation_discovery_v1_discovery_pb.GetServiceRequest.deserializeBinary(new Uint8Array(buffer_arg));
}

function serialize_constellation_discovery_v1_GetServiceResponse(arg) {
  if (!(arg instanceof constellation_discovery_v1_discovery_pb.GetServiceResponse)) {
    throw new Error('Expected argument of type constellation.discovery.v1.GetServiceResponse');
  }
  return Buffer.from(arg.serializeBinary());
}

function deserialize_constellation_discovery_v1_GetServiceResponse(buffer_arg) {
  return constellation_discovery_v1_discovery_pb.GetServiceResponse.deserializeBinary(new Uint8Array(buffer_arg));
}

function serialize_constellation_discovery_v1_HeartbeatRequest(arg) {
  if (!(arg instanceof constellation_discovery_v1_discovery_pb.HeartbeatRequest)) {
    throw new Error('Expected argument of type constellation.discovery.v1.HeartbeatRequest');
  }
  return Buffer.from(arg.serializeBinary());
}

function deserialize_constellation_discovery_v1_HeartbeatRequest(buffer_arg) {
  return constellation_discovery_v1_discovery_pb.HeartbeatRequest.deserializeBinary(new Uint8Array(buffer_arg));
}

function serialize_constellation_discovery_v1_HeartbeatResponse(arg) {
  if (!(arg instanceof constellation_discovery_v1_discovery_pb.HeartbeatResponse)) {
    throw new Error('Expected argument of type constellation.discovery.v1.HeartbeatResponse');
  }
  return Buffer.from(arg.serializeBinary());
}

function deserialize_constellation_discovery_v1_HeartbeatResponse(buffer_arg) {
  return constellation_discovery_v1_discovery_pb.HeartbeatResponse.deserializeBinary(new Uint8Array(buffer_arg));
}

function serialize_constellation_discovery_v1_ListServicesRequest(arg) {
  if (!(arg instanceof constellation_discovery_v1_discovery_pb.ListServicesRequest)) {
    throw new Error('Expected argument of type constellation.discovery.v1.ListServicesRequest');
  }
  return Buffer.from(arg.serializeBinary());
}

function deserialize_constellation_discovery_v1_ListServicesRequest(buffer_arg) {
  return constellation_discovery_v1_discovery_pb.ListServicesRequest.deserializeBinary(new Uint8Array(buffer_arg));
}

function serialize_constellation_discovery_v1_ListServicesResponse(arg) {
  if (!(arg instanceof constellation_discovery_v1_discovery_pb.ListServicesResponse)) {
    throw new Error('Expected argument of type constellation.discovery.v1.ListServicesResponse');
  }
  return Buffer.from(arg.serializeBinary());
}

function deserialize_constellation_discovery_v1_ListServicesResponse(buffer_arg) {
  return constellation_discovery_v1_discovery_pb.ListServicesResponse.deserializeBinary(new Uint8Array(buffer_arg));
}

function serialize_constellation_discovery_v1_RegisterRequest(arg) {
  if (!(arg instanceof constellation_discovery_v1_discovery_pb.RegisterRequest)) {
    throw new Error('Expected argument of type constellation.discovery.v1.RegisterRequest');
  }
  return Buffer.from(arg.serializeBinary());
}

function deserialize_constellation_discovery_v1_RegisterRequest(buffer_arg) {
  return constellation_discovery_v1_discovery_pb.RegisterRequest.deserializeBinary(new Uint8Array(buffer_arg));
}

function serialize_constellation_discovery_v1_RegisterResponse(arg) {
  if (!(arg instanceof constellation_discovery_v1_discovery_pb.RegisterResponse)) {
    throw new Error('Expected argument of type constellation.discovery.v1.RegisterResponse');
  }
  return Buffer.from(arg.serializeBinary());
}

function deserialize_constellation_discovery_v1_RegisterResponse(buffer_arg) {
  return constellation_discovery_v1_discovery_pb.RegisterResponse.deserializeBinary(new Uint8Array(buffer_arg));
}

function serialize_constellation_discovery_v1_WatchRequest(arg) {
  if (!(arg instanceof constellation_discovery_v1_discovery_pb.WatchRequest)) {
    throw new Error('Expected argument of type constellation.discovery.v1.WatchRequest');
  }
  return Buffer.from(arg.serializeBinary());
}

function deserialize_constellation_discovery_v1_WatchRequest(buffer_arg) {
  return constellation_discovery_v1_discovery_pb.WatchRequest.deserializeBinary(new Uint8Array(buffer_arg));
}

function serialize_constellation_discovery_v1_WatchResponse(arg) {
  if (!(arg instanceof constellation_discovery_v1_discovery_pb.WatchResponse)) {
    throw new Error('Expected argument of type constellation.discovery.v1.WatchResponse');
  }
  return Buffer.from(arg.serializeBinary());
}

function deserialize_constellation_discovery_v1_WatchResponse(buffer_arg) {
  return constellation_discovery_v1_discovery_pb.WatchResponse.deserializeBinary(new Uint8Array(buffer_arg));
}


var DiscoveryServiceService = exports.DiscoveryServiceService = {
  // Register a service instance. Returns a lease for heartbeating.
register: {
    path: '/constellation.discovery.v1.DiscoveryService/Register',
    requestStream: false,
    responseStream: false,
    requestType: constellation_discovery_v1_discovery_pb.RegisterRequest,
    responseType: constellation_discovery_v1_discovery_pb.RegisterResponse,
    requestSerialize: serialize_constellation_discovery_v1_RegisterRequest,
    requestDeserialize: deserialize_constellation_discovery_v1_RegisterRequest,
    responseSerialize: serialize_constellation_discovery_v1_RegisterResponse,
    responseDeserialize: deserialize_constellation_discovery_v1_RegisterResponse,
  },
  // Renew a lease. Must be called before TTL expires.
heartbeat: {
    path: '/constellation.discovery.v1.DiscoveryService/Heartbeat',
    requestStream: false,
    responseStream: false,
    requestType: constellation_discovery_v1_discovery_pb.HeartbeatRequest,
    responseType: constellation_discovery_v1_discovery_pb.HeartbeatResponse,
    requestSerialize: serialize_constellation_discovery_v1_HeartbeatRequest,
    requestDeserialize: deserialize_constellation_discovery_v1_HeartbeatRequest,
    responseSerialize: serialize_constellation_discovery_v1_HeartbeatResponse,
    responseDeserialize: deserialize_constellation_discovery_v1_HeartbeatResponse,
  },
  // Gracefully remove a service instance.
deregister: {
    path: '/constellation.discovery.v1.DiscoveryService/Deregister',
    requestStream: false,
    responseStream: false,
    requestType: constellation_discovery_v1_discovery_pb.DeregisterRequest,
    responseType: constellation_discovery_v1_discovery_pb.DeregisterResponse,
    requestSerialize: serialize_constellation_discovery_v1_DeregisterRequest,
    requestDeserialize: deserialize_constellation_discovery_v1_DeregisterRequest,
    responseSerialize: serialize_constellation_discovery_v1_DeregisterResponse,
    responseDeserialize: deserialize_constellation_discovery_v1_DeregisterResponse,
  },
  // Query registered services with optional filters.
listServices: {
    path: '/constellation.discovery.v1.DiscoveryService/ListServices',
    requestStream: false,
    responseStream: false,
    requestType: constellation_discovery_v1_discovery_pb.ListServicesRequest,
    responseType: constellation_discovery_v1_discovery_pb.ListServicesResponse,
    requestSerialize: serialize_constellation_discovery_v1_ListServicesRequest,
    requestDeserialize: deserialize_constellation_discovery_v1_ListServicesRequest,
    responseSerialize: serialize_constellation_discovery_v1_ListServicesResponse,
    responseDeserialize: deserialize_constellation_discovery_v1_ListServicesResponse,
  },
  // Get a specific service instance by ID.
getService: {
    path: '/constellation.discovery.v1.DiscoveryService/GetService',
    requestStream: false,
    responseStream: false,
    requestType: constellation_discovery_v1_discovery_pb.GetServiceRequest,
    responseType: constellation_discovery_v1_discovery_pb.GetServiceResponse,
    requestSerialize: serialize_constellation_discovery_v1_GetServiceRequest,
    requestDeserialize: deserialize_constellation_discovery_v1_GetServiceRequest,
    responseSerialize: serialize_constellation_discovery_v1_GetServiceResponse,
    responseDeserialize: deserialize_constellation_discovery_v1_GetServiceResponse,
  },
  // Stream real-time changes (new registrations, status changes, removals).
watch: {
    path: '/constellation.discovery.v1.DiscoveryService/Watch',
    requestStream: false,
    responseStream: true,
    requestType: constellation_discovery_v1_discovery_pb.WatchRequest,
    responseType: constellation_discovery_v1_discovery_pb.WatchResponse,
    requestSerialize: serialize_constellation_discovery_v1_WatchRequest,
    requestDeserialize: deserialize_constellation_discovery_v1_WatchRequest,
    responseSerialize: serialize_constellation_discovery_v1_WatchResponse,
    responseDeserialize: deserialize_constellation_discovery_v1_WatchResponse,
  },
};

exports.DiscoveryServiceClient = grpc.makeGenericClientConstructor(DiscoveryServiceService, 'DiscoveryService');
