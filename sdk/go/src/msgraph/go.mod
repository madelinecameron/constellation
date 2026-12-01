module github.com/madelinecameron/constellation/sdk/go/src/msgraph

go 1.24.0

require (
	github.com/madelinecameron/constellation/sdk/go/src/adapter v0.0.0
	github.com/madelinecameron/constellation/sdk/go/src/httpclient v0.0.0
	github.com/madelinecameron/constellation/sdk/go/src/oauth v0.0.0
)

replace (
	github.com/madelinecameron/constellation/sdk/go/src/adapter => ../adapter
	github.com/madelinecameron/constellation/sdk/go/src/httpclient => ../httpclient
	github.com/madelinecameron/constellation/sdk/go/src/oauth => ../oauth
)
