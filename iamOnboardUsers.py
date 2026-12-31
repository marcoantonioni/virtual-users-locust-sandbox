"""
https://opensource.org/license/mit/
MIT License

Author: Antonioni Marco

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""

from bawsys import bawEnvironment as bpmEnv
import bawsys.bawCommandLineManager as clpm
import bawsys.bawCredentialsManager as creds
from bawsys import bawUtils as bawUtils
import sys, logging
from json import JSONDecodeError
import requests

requests.packages.urllib3.disable_warnings() 

# IAM address (cp-console)
def _accessToken(baseHost, userName, userPassword):
    """Retrieve an access token from the IAM identity provider (cp-console) of IBM Cloud Pak.

    Sends a POST request with the password grant (TLS verification disabled, timeout bawUtils.HTTP_TIMEOUT). A non successful status code, a response that is not valid JSON or without the 'access_token' key is handled and logged as error.

    Args:
        baseHost (str): The base URL of the IAM service, without trailing slash.
        userName (str): The user name used to authenticate.
        userPassword (str): The password of the user.
    Returns:
        str: The access token, or None if the token could not be retrieved.
    Raises:
        requests.exceptions.RequestException: on network errors (including ConnectionError, Timeout and invalid URL) of the POST request.
        TypeError: if baseHost is not a string (for example None).
    """
    access_token : str = None
    # form data is url-encoded by requests, safe for passwords with special characters
    params = {"grant_type": "password", "username": userName, "password": userPassword, "scope": "openid"}
    my_headers = {'Content-Type': 'application/x-www-form-urlencoded;charset=UTF-8'}
    response = requests.post(url=baseHost+"/idprovider/v1/auth/identitytoken", data=params, headers=my_headers, verify=False, timeout=bawUtils.HTTP_TIMEOUT)
    if logging.getLogger().isEnabledFor(logging.DEBUG):
        logging.debug("_accessToken status code: %s", response.status_code)
    if response.status_code == 200:
        try:
            access_token = response.json()["access_token"]                
        except JSONDecodeError:
            logging.error("_accessToken error, user %s, response could not be decoded as JSON", userName)
        except KeyError:
            logging.error("_accessToken error, user %s, did not contain expected key 'access_token'", userName)
    else:
        logging.error("_accessToken error, status code: %d, message: %s", response.status_code, response.text)
    return access_token

# CP4BA address (cpd-cp4ba)
def _cp4baToken(baseHost, userName, iamToken):
    """Retrieve the CP4BA (Zen) token from the CP4BA server (cpd-cp4ba) using the IAM token.

    Sends a GET request to validate the authentication (TLS verification disabled, timeout bawUtils.HTTP_TIMEOUT). A non successful status code, a response that is not valid JSON or without the 'accessToken' key is handled and logged as error.

    Args:
        baseHost (str): The base URL of the CP4BA server, without trailing slash.
        userName (str): The user name used to authenticate.
        iamToken (str): The IAM access token obtained from the IAM service.
    Returns:
        str: The CP4BA access token, or None if it could not be retrieved.
    Raises:
        requests.exceptions.RequestException: on network errors (including ConnectionError, Timeout and invalid URL) of the GET request.
        TypeError: if baseHost is not a string (for example None).
    """
    cp4ba_token : str = None
    my_headers = {'username': userName, 'iam-token': iamToken }    
    response = requests.get(url=baseHost+"/v1/preauth/validateAuth", headers=my_headers, verify=False, timeout=bawUtils.HTTP_TIMEOUT)
    if logging.getLogger().isEnabledFor(logging.DEBUG):
        logging.debug("_cp4baToken status code: %s", response.status_code)
    if response.status_code == 200:
        try:
            cp4ba_token = response.json()["accessToken"]                
        except JSONDecodeError:
            logging.error("_cp4baToken error, user %s, response could not be decoded as JSON", userName)
        except KeyError:
            logging.error("_cp4baToken error, user %s, did not contain expected key 'accessToken'", userName)
    else:
        logging.error("_cp4baToken error, status code: %d, messge: %s", response.status_code, response.text)
    return cp4ba_token

def _userOnboard(bpmEnvironment : bpmEnv.BpmEnvironment, users, domainName):
    """Onboard a list of users in the given domain through the Zen user management bulk API.

    It gets the IAM token and the CP4BA token with the IAM user of the environment, then sends the users with a bulk POST request and logs the outcome for each user. Users without name, email or domain are logged as error and skipped. If a token cannot be obtained nothing is sent. Errors decoding the response are handled and logged.

    Args:
        bpmEnvironment (bawsys.bawEnvironment.BpmEnvironment): The BAW environment with the host URLs and the IAM user credentials.
        users (list[bawsys.bawCredentialsManager.UserCredentials]): The credentials of the users to onboard.
        domainName (str): The name of the realm (domain) to onboard the users in.
    Returns:
        None
    Raises:
        requests.exceptions.RequestException: on network errors (including ConnectionError and Timeout) of the HTTP requests.
        TypeError: if users is None or not iterable.
        AttributeError: if an item of users has no getName() or getEmail() method.
    """
    access_token : str = None

    hostUrl : str = bawUtils.removeSlash(bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_BASE_HOST), False)
    iamUrl = bawUtils.removeSlash(bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_IAM_HOST), False)
    
    powerUser = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_IAM_USER_NAME)
    powerUserPassword = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_IAM_USER_PASSWORD)
    access_token : str = _accessToken(iamUrl, powerUser, powerUserPassword)
    if access_token != None:
        zenToken = _cp4baToken(hostUrl, powerUser, access_token)
        if zenToken != None:
            params = []
            user: creds.UserCredentials = None 
            for user in users:
                userName = user.getName()
                userMail = user.getEmail()
                if userName != None and userMail != None and domainName != None and userName != "" and userMail != "" and domainName != "":
                    jsonUserInfo = { 
                                    'username':userName, 'displayName':userName, 'email':userMail,
                                    'authenticator':'external', 'user_roles':['zen_user_role'],
                                    'misc':{ 'realm_name':domainName, 'extAttributes':{} }
                                    }
                    params.append( jsonUserInfo )
                else:
                    logging.error("_userOnboard error, wrong parameter values userName[%s], userMail[%s] domainName[%s]", userName, userMail, domainName)

            my_headers = {'Content-Type': 'application/json', 'Accept': 'application/json', 'Authorization': 'Bearer '+zenToken}
            response = requests.post(url=hostUrl+"/usermgmt/v1/user/bulk", headers=my_headers, json=params, verify=False, timeout=bawUtils.HTTP_TIMEOUT)
            if logging.getLogger().isEnabledFor(logging.DEBUG):
                logging.debug("_onboardUser status code: %s", response.status_code)
            if response.status_code == 200:
                try:
                    countOnboarded = 0
                    respJson = response.json()
                    respResult = respJson["result"]
                    respMsgCode: str = respJson["_messageCode_"]
                    respMessage = respJson["message"]
                    for rr in respResult:
                        resultUserUid = rr["uid"]
                        resultUserName = rr["username"]
                        resultUserMessage = rr["message"]
                        if respMsgCode.lower() == "success":
                            if resultUserMessage!= None and resultUserMessage == "User created":
                                countOnboarded += 1
                            logging.info("User [%s] onboarded in domain [%s], message[%s], new user id[%s]", resultUserName, domainName, resultUserMessage, resultUserUid )
                        else:
                            logging.error("ERROR _onboardUser, username[%s], message code[%s] message[%s] %s", resultUserName, respMsgCode, respMessage, resultUserMessage)
                    logging.info("Total onboarded users [%d] in a list of [%d]", countOnboarded, len(respResult))
                except JSONDecodeError:
                    logging.error("_onboardUser error, response could not be decoded as JSON")
                except KeyError:
                    logging.error("_onboardUser error, did not contain expected key 'access_token'")
            else:
                logging.error("_userOnboard error, status code: %d, messge: %s", response.status_code, response.text)

def main(argv):
    """Entry point of the script: onboard the users of a file in the IAM domain.

    Options: -e/--environment environment file, -f/--file users file, -d/--domain domain name. If the command line arguments are not valid nothing is done.

    Args:
        argv (list): The command line arguments (without the script name).
    Returns:
        None
    Raises:
        TypeError: if argv is None, or the environment file (-e) or the users file (-f) is not given.
        OSError: if the environment file or the users file cannot be opened or read.
        UnicodeDecodeError: if the users file cannot be decoded.
        csv.Error: if the users file is not a valid CSV file.
        SystemExit: if a user range definition in the users file is not valid.
        requests.exceptions.RequestException: on network errors (including ConnectionError and Timeout).
    """
    logger = logging.getLogger('root')
    logger.setLevel(logging.INFO)    

    bpmEnvironment : bpmEnv.BpmEnvironment = bpmEnv.BpmEnvironment()
    cmdLineMgr = clpm.CommandLineParamsManager()
    cmdLineMgr.builDictionary(argv, "e:f:d:", ["environment=","file=","domain="])
    if cmdLineMgr.isExit() == False:
        _fullPathBawEnv = cmdLineMgr.getParam("e", "environment")
        _fullPathUsers = cmdLineMgr.getParam("f", "file")
        domainName = cmdLineMgr.getParam("d", "domain")
        bpmEnvironment.loadEnvironment(_fullPathBawEnv)
        bpmEnvironment.dumpValues()
        credMgr = creds.CredentialsManager()
        credMgr.setupCredentials(_fullPathUsers, bpmEnvironment)    
        _userOnboard(bpmEnvironment, credMgr.user_credentials, domainName)

if __name__ == "__main__":
    main(sys.argv[1:])
