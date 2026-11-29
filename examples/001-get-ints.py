##
## Now, let's convert that raw string of JSON data we got back
## from our HTTP response object and convert it to a Python
## dictionary using json.loads()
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

jsonData = json.loads(httpResponse.text)
print('Here is that same JSON raw string of JSON text as a Python dictionary!')
print('All thanks to the built-in Python json module and the loads method!')
print(jsonData)
print()

##
## End of file...
