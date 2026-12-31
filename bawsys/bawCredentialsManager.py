"""
https://opensource.org/license/mit/
MIT License

Author: Antonioni Marco

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""

import logging, csv, random
from collections import deque
import bawsys.bawEnvironment as bpmEnv
import bawsys.bawSystem as bawSys


#--------------------------------------------
class UserCredentials:
    def __init__(self, name, password, email):
        self.name = name
        self.password = password
        self.email = email

    def getName(self):
        return self.name

    def getPassword(self):
        return self.password
    
    def getEmail(self):
        return self.email
    
    pass

#--------------------------------------------
class CredentialsManager:

    def __init__(self):
        self.userStrategyTwins = False        
        self.user_credentials = deque()

    def setupCredentials(self, fullPathName, bpmEnvironment : bpmEnv.BpmEnvironment ):
        temp_user_credentials = []        
        
        logging.debug("Loading credentials from: %s", fullPathName)

        self.userStrategy = bpmEnvironment.getValue(bpmEnvironment.keyBAW_USERS_STRATEGY)
        if self.userStrategy != None and self.userStrategy == bpmEnvironment.valBAW_USERS_STRATEGY_TWINS:
            self.userStrategyTwins = True

        with open(fullPathName,'r') as data:
            for item in csv.DictReader(data, skipinitialspace=True):
                userName = bawSys.preparePropertyItem(item, 'NAME')
                if userName == None or userName.startswith('#'):
                    continue

                userPassword = bawSys.preparePropertyItem(item, 'PASSWORD')
                if userPassword == None or userPassword == "":
                    logging.error('User %s skipped, has no password.', userName)
                    continue

                userEmail = bawSys.preparePropertyItem(item, 'EMAIL')
                if userEmail == None:
                    userEmail = ""

                for usr in bawSys.expandUserNames( userName ):
                    temp_user_credentials.append(UserCredentials(usr, userPassword, userEmail))
                    # password is never logged
                    logging.debug('User %s, email %s', usr, userEmail)
        
        # FIFO keeps the file order, LIFO reverses it, RANDOM shuffles it
        userOrderMode = bpmEnvironment.getValue(bpmEnvironment.keyBAW_USER_ORDER_MODE)
        if userOrderMode == bpmEnvironment.valBAW_USER_ORDER_MODE_SORTED_LIFO:
            temp_user_credentials.reverse()
        elif userOrderMode == bpmEnvironment.valBAW_USER_ORDER_MODE_SORTED_RANDOM:
            random.shuffle(temp_user_credentials)
        self.user_credentials.extend(temp_user_credentials)

        logging.debug("Loaded [%d] users, using strategy [%s]", len(self.user_credentials), self.userStrategy)
        

    def getNextUserCredentials(self):
        userCreds = None
        if len(self.user_credentials) > 0:
            userCreds = self.user_credentials.pop()
            if self.userStrategyTwins == True:
                self.user_credentials.appendleft(userCreds)
        else:
            logging.debug("Warning, no more user credential available")
        return userCreds
