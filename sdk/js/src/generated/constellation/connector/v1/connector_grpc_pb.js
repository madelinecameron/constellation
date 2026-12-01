// GENERATED CODE -- DO NOT EDIT!

'use strict';
var grpc = require('@grpc/grpc-js');
var constellation_connector_v1_connector_pb = require('../../../constellation/connector/v1/connector_pb.js');

function serialize_constellation_connector_v1_ExecuteRequest(arg) {
  if (!(arg instanceof constellation_connector_v1_connector_pb.ExecuteRequest)) {
    throw new Error('Expected argument of type constellation.connector.v1.ExecuteRequest');
  }
  return Buffer.from(arg.serializeBinary());
}

function deserialize_constellation_connector_v1_ExecuteRequest(buffer_arg) {
  return constellation_connector_v1_connector_pb.ExecuteRequest.deserializeBinary(new Uint8Array(buffer_arg));
}

function serialize_constellation_connector_v1_ExecuteResponse(arg) {
  if (!(arg instanceof constellation_connector_v1_connector_pb.ExecuteResponse)) {
    throw new Error('Expected argument of type constellation.connector.v1.ExecuteResponse');
  }
  return Buffer.from(arg.serializeBinary());
}

function deserialize_constellation_connector_v1_ExecuteResponse(buffer_arg) {
  return constellation_connector_v1_connector_pb.ExecuteResponse.deserializeBinary(new Uint8Array(buffer_arg));
}

function serialize_constellation_connector_v1_GetCapabilitiesRequest(arg) {
  if (!(arg instanceof constellation_connector_v1_connector_pb.GetCapabilitiesRequest)) {
    throw new Error('Expected argument of type constellation.connector.v1.GetCapabilitiesRequest');
  }
  return Buffer.from(arg.serializeBinary());
}

function deserialize_constellation_connector_v1_GetCapabilitiesRequest(buffer_arg) {
  return constellation_connector_v1_connector_pb.GetCapabilitiesRequest.deserializeBinary(new Uint8Array(buffer_arg));
}

function serialize_constellation_connector_v1_GetCapabilitiesResponse(arg) {
  if (!(arg instanceof constellation_connector_v1_connector_pb.GetCapabilitiesResponse)) {
    throw new Error('Expected argument of type constellation.connector.v1.GetCapabilitiesResponse');
  }
  return Buffer.from(arg.serializeBinary());
}

function deserialize_constellation_connector_v1_GetCapabilitiesResponse(buffer_arg) {
  return constellation_connector_v1_connector_pb.GetCapabilitiesResponse.deserializeBinary(new Uint8Array(buffer_arg));
}

function serialize_constellation_connector_v1_VerifyRequest(arg) {
  if (!(arg instanceof constellation_connector_v1_connector_pb.VerifyRequest)) {
    throw new Error('Expected argument of type constellation.connector.v1.VerifyRequest');
  }
  return Buffer.from(arg.serializeBinary());
}

function deserialize_constellation_connector_v1_VerifyRequest(buffer_arg) {
  return constellation_connector_v1_connector_pb.VerifyRequest.deserializeBinary(new Uint8Array(buffer_arg));
}

function serialize_constellation_connector_v1_VerifyResponse(arg) {
  if (!(arg instanceof constellation_connector_v1_connector_pb.VerifyResponse)) {
    throw new Error('Expected argument of type constellation.connector.v1.VerifyResponse');
  }
  return Buffer.from(arg.serializeBinary());
}

function deserialize_constellation_connector_v1_VerifyResponse(buffer_arg) {
  return constellation_connector_v1_connector_pb.VerifyResponse.deserializeBinary(new Uint8Array(buffer_arg));
}


var ConnectorServiceService = exports.ConnectorServiceService = {
  // Returns all capabilities this connector supports.
getCapabilities: {
    path: '/constellation.connector.v1.ConnectorService/GetCapabilities',
    requestStream: false,
    responseStream: false,
    requestType: constellation_connector_v1_connector_pb.GetCapabilitiesRequest,
    responseType: constellation_connector_v1_connector_pb.GetCapabilitiesResponse,
    requestSerialize: serialize_constellation_connector_v1_GetCapabilitiesRequest,
    requestDeserialize: deserialize_constellation_connector_v1_GetCapabilitiesRequest,
    responseSerialize: serialize_constellation_connector_v1_GetCapabilitiesResponse,
    responseDeserialize: deserialize_constellation_connector_v1_GetCapabilitiesResponse,
  },
  // Executes a specific capability with provided parameters and OAuth token.
execute: {
    path: '/constellation.connector.v1.ConnectorService/Execute',
    requestStream: false,
    responseStream: false,
    requestType: constellation_connector_v1_connector_pb.ExecuteRequest,
    responseType: constellation_connector_v1_connector_pb.ExecuteResponse,
    requestSerialize: serialize_constellation_connector_v1_ExecuteRequest,
    requestDeserialize: deserialize_constellation_connector_v1_ExecuteRequest,
    responseSerialize: serialize_constellation_connector_v1_ExecuteResponse,
    responseDeserialize: deserialize_constellation_connector_v1_ExecuteResponse,
  },
  // Verifies the supplied credentials by performing a low-cost upstream call.
// Used both on initial connect and by the daily credential-sweep job.
verify: {
    path: '/constellation.connector.v1.ConnectorService/Verify',
    requestStream: false,
    responseStream: false,
    requestType: constellation_connector_v1_connector_pb.VerifyRequest,
    responseType: constellation_connector_v1_connector_pb.VerifyResponse,
    requestSerialize: serialize_constellation_connector_v1_VerifyRequest,
    requestDeserialize: deserialize_constellation_connector_v1_VerifyRequest,
    responseSerialize: serialize_constellation_connector_v1_VerifyResponse,
    responseDeserialize: deserialize_constellation_connector_v1_VerifyResponse,
  },
};

exports.ConnectorServiceClient = grpc.makeGenericClientConstructor(ConnectorServiceService, 'ConnectorService');
