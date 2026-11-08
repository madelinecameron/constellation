module github.com/clawband/connector-wrappers/golang/msgraph

go 1.24.0

require (
	github.com/clawband/connector-wrappers/golang/adapter v0.0.0
	github.com/clawband/connector-wrappers/golang/httpclient v0.0.0
	github.com/clawband/connector-wrappers/golang/oauth v0.0.0
)

replace (
	github.com/clawband/connector-wrappers/golang/adapter => ../adapter
	github.com/clawband/connector-wrappers/golang/httpclient => ../httpclient
	github.com/clawband/connector-wrappers/golang/oauth => ../oauth
)
