##
## Let's start out by just taking a look at what the
## Cisco CSR1000v is going to return to us using the 
## OPEN IETF interface YANG data model and review
## the base Python code that will fire up our Flask
## web application!
##
import os
import requests
import json
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

## Router connection details come from environment variables
## (see .env.example) so no passwords are stored in the code.
routerHost = os.environ.get("ROUTER_HOST", "192.168.1.129")
apiURI = "https://{}/restconf/data/ietf-interfaces:interfaces".format(routerHost)

headers = {
    "Accept": "application/yang-data+json",
    "Content-type":"application/yang-data+json"
}

basicauth = (os.environ["ROUTER_USERNAME"], os.environ["ROUTER_PASSWORD"])

httpResponse = requests.get(apiURI, auth=basicauth, headers=headers, verify=False, timeout=10)
print('Printing the raw string of text that represents the JSON object...')
print(httpResponse.text)

##
## End of file...
