"""
https://opensource.org/license/mit/
MIT License

Author: Antonioni Marco

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""

from jproperties import Properties

class LdifConfiguration:
    """Configuration used to generate the LDIF file of the virtual users, loaded from a Java-style properties file.

    Attributes:
        configFullPathName (str): Full path name of the loaded properties file, None until loadConfiguration() is called.
        configValues (jproperties.Properties): Properties read from the file, None until loadConfiguration() is called.
        keyLDIF_* (str): Names of the supported configuration keys (domain name and suffix, user prefix, password and total, group prefix, groups definition).
    """
    configFullPathName : str = None
    configValues : Properties = None

    keyLDIF_DOMAIN_NAME : str = "LDIF_DOMAIN_NAME"
    keyLDIF_DOMAIN_NAME_SUFFIX : str = "LDIF_DOMAIN_NAME_SUFFIX"

    keyLDIF_USER_PREFIX : str = "LDIF_USER_PREFIX"
    keyLDIF_USER_PASSWORD : str = "LDIF_USER_PASSWORD"
    keyLDIF_USERS_TOTAL : str = "LDIF_USERS_TOTAL"

    keyLDIF_GROUP_ALL_USER_PREFIX: str = "LDIF_GROUP_ALL_USER_PREFIX"

    # No spaces in group name, userOffset and totNextUsers are integers
    # userOffset: first user at offset (from 0 to LDIF_LDIF_USERS_TOTAL - 1 from the list of all users 
    # totNextUsers: how match users in the group following the first user at userOffset
    # Line format 
    # [GroupName:userOffset:totNextUsers] | [GroupName:userOffset:totNextUsers]
    keyLDIF_GROUPS : str = "LDIF_GROUPS"

    def loadConfiguration(self, fullPathName):
        """Load the properties file with the LDIF configuration.

        Args:
            fullPathName (str): Full path name of the properties file.
        Returns:
            None
        Raises:
            OSError: if the file cannot be opened (e.g. FileNotFoundError, PermissionError).
            TypeError: if fullPathName is not a valid path.
            UnicodeDecodeError: if the file content cannot be decoded.
        """
        self.configFullPathName = fullPathName
        self.configValues = Properties()
        with open(self.configFullPathName, 'rb') as rRrops:
            self.configValues.load(rRrops)

    def getValue(self, key):
        """Return the value of a configuration key.

        Args:
            key (str): Name of the configuration key.
        Returns:
            str: The raw value of the key, or None if the key is not defined.
        Raises:
            AttributeError: if loadConfiguration() has not been called yet (configValues is None).
        """
        data = None
        cfgVal = self.configValues.get(key)
        if cfgVal != None:
            data = cfgVal.data
        return data

    def dumpValues(self):
        """Print the loaded configuration to standard output.

        Values of keys containing 'PASSWORD' are masked with asterisks.

        Args:
            None
        Returns:
            None
        Raises:
            AttributeError: if loadConfiguration() has not been called yet (configValues is None).
        """
        print("*** LDIF CONFIGURATION ***")
        for k in self.configValues.keys():
            cfgVal = self.configValues.get(k)
            if cfgVal != None:
                # never print secrets
                value = "********" if "PASSWORD" in k.upper() else cfgVal.data
                print(k+"="+value)
        print("***********************")

