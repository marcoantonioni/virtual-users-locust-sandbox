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
    """Credentials of a single virtual user.

    Attributes:
        name (str): User name.
        password (str): User password.
        email (str): User email address, an empty string if not defined.
    """
    def __init__(self, name, password, email):
        """Store the credentials of a user.

        Args:
            name (str): User name.
            password (str): User password.
            email (str): User email address.
        Returns:
            None
        Raises:
            None. (only assigns attributes)
        """
        self.name = name
        self.password = password
        self.email = email

    def getName(self):
        """Return the user name.

        Args:
            None
        Returns:
            str: The user name.
        Raises:
            None. (plain attribute access)
        """
        return self.name

    def getPassword(self):
        """Return the user password.

        Args:
            None
        Returns:
            str: The user password.
        Raises:
            None. (plain attribute access)
        """
        return self.password
    
    def getEmail(self):
        """Return the user email address.

        Args:
            None
        Returns:
            str: The user email address, an empty string if not defined.
        Raises:
            None. (plain attribute access)
        """
        return self.email
    
    pass

#--------------------------------------------
class CredentialsManager:
    """Load the virtual users credentials from a CSV file and hand them out one at a time.

    Attributes:
        userStrategyTwins (bool): True if the users strategy is TWINS (a user is given back to the pool after being served), False otherwise.
        user_credentials (collections.deque): Available UserCredentials instances; users are served from the right end.
        userStrategy (str): Configured users strategy (set by setupCredentials(); None if not configured).
    """

    def __init__(self):
        """Create the manager with an empty credentials pool.

        Args:
            None
        Returns:
            None
        Raises:
            None. (only initializes attributes)
        """
        self.userStrategyTwins = False        
        self.user_credentials = deque()

    def setupCredentials(self, fullPathName, bpmEnvironment : bpmEnv.BpmEnvironment ):
        """Load the user credentials from a CSV file into the pool.

        The CSV file must have the columns NAME, PASSWORD and EMAIL (the last one is optional); NAME can be a single user or a range such as 'user1..user10'. Rows without name, with a name starting with '#' are skipped, rows without password are skipped and logged as error. The loading order is changed according to the user order mode of the environment (FIFO, LIFO reversed, RANDOM shuffled). Passwords are never logged.

        Args:
            fullPathName (str): Full path name of the credentials CSV file.
            bpmEnvironment (bawEnv.BpmEnvironment): Environment providing the users strategy and the users order mode.
        Returns:
            None
        Raises:
            OSError: if the CSV file cannot be opened (e.g. FileNotFoundError, PermissionError).
            UnicodeDecodeError: if the file content cannot be decoded.
            csv.Error: if the CSV content is malformed.
            AttributeError: if a CSV cell contains a non-string value (e.g. a row with too many fields).
            SystemExit: if a user range definition in the NAME column is not valid (see bawSystem.expandUserNames()).
        """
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
        """Get the next available user credentials from the pool.

        The credentials are removed from the pool; with the TWINS strategy they are put back at the other end of the pool, so that they are reused after all the other users.

        Args:
            None
        Returns:
            UserCredentials: The next user credentials, or None if the pool is empty (a debug message is logged).
        Raises:
            None. (an empty pool is handled by returning None)
        """
        userCreds = None
        if len(self.user_credentials) > 0:
            userCreds = self.user_credentials.pop()
            if self.userStrategyTwins == True:
                self.user_credentials.appendleft(userCreds)
        else:
            logging.debug("Warning, no more user credential available")
        return userCreds
