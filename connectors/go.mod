// Keeps the imported connectors out of the root module so `go build ./...`
// covers only Constellation's own Go code.
module github.com/madelinecameron/constellation/connectors

go 1.26.0
