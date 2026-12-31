"""
https://opensource.org/license/mit/
MIT License

Author: Antonioni Marco

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""

import sys, logging
import bawsys.bawCommandLineManager as clpm
from bawsys import bawLdiffConfiguration as bawLdif

class LdifUser:
    """
    Represents an LDIF user record (a posixAccount/inetOrgPerson entry).

    Attributes:
        userName (str): The username and Surname of the user.
        password (str): The password for the user.
        domainName (str): The domain name of the user.
        domainNameSuffix (str): The domain name suffix of the user.
        uidNumber (int): The user ID number of the user.
        gidNumber (int): The group ID number of the user.

    Methods:
        getUserName(): Returns the username of the user.
        formatLdifRecord(): Returns the LDIF record for the user.
    """
    def __init__(self, userName: str, password: str, domainName: str, domainNameSuffix: str, uidNumber: int, gidNumber: int):
        """Initialize an LDIF user record.

        Only stores the given values in the instance attributes; no validation is done.

        Args:
            userName (str): The username (also used as cn, sn and uid).
            password (str): The password written in the userpassword attribute.
            domainName (str): The domain name (first dc component).
            domainNameSuffix (str): The domain name suffix (second dc component).
            uidNumber (int): The POSIX user ID number.
            gidNumber (int): The POSIX group ID number.
        Returns:
            None
        Raises:
            None. (the values are only stored, nothing can fail)
        """
        self.userName: str = userName
        self.password: str = password
        self.domainName = domainName
        self.domainNameSuffix = domainNameSuffix
        self.uidNumber = uidNumber
        self.gidNumber = gidNumber
        pass

    def getUserName(self):
        """Return the username of the user.

        Args:
            None
        Returns:
            str: The username stored in the userName attribute.
        Raises:
            None. (simple attribute access)
        """
        return self.userName
    
    def formatLdifRecord(self):
        """Format the user as an LDIF record.

        The record has no trailing blank line; the caller is responsible for the separator.

        Args:
            None
        Returns:
            str: The multi-line LDIF text (dn, uid, cn, sn, userpassword, objectClass, uidNumber, gidNumber, homeDirectory and mail attributes), each line ending with a newline.
        Raises:
            TypeError: If userName, password, domainName or domainNameSuffix is not a str (string concatenation).
        """
        record = "dn: uid="+self.userName+",dc="+self.domainName+",dc="+self.domainNameSuffix+"\n"
        record += "uid: "+self.userName+"\n"
        record += "cn: "+self.userName+"\n"
        record += "sn: "+self.userName+"\n"
        record += "userpassword: "+self.password+"\n"
        record += "objectClass: top\n"
        record += "objectClass: posixAccount\n"
        record += "objectClass: organizationalPerson\n"
        record += "objectClass: inetOrgPerson\n"
        record += "objectClass: person\n"
        record += "uidNumber: "+str(self.uidNumber)+"\n"
        record += "gidNumber: "+str(self.gidNumber)+"\n"
        record += "homeDirectory: /home/"+self.userName+"/\n"
        record += "mail: "+self.userName+"@"+self.domainName+"."+self.domainNameSuffix+"\n"
        # record += "\n"
        return record
    
class LdifGroup:
    """
    Represents a group (groupOfNames) in an LDAP directory.

    Attributes:
        groupName (str): The name of the group.
        domainName (str): The name of the domain.
        domainNameSuffix (str): The suffix of the domain.
        users (LdifUser): The users belonging to the group.

    Methods:
        getGroupName(): Returns the name of the group.
        formatLdifRecord(): Returns a formatted LDIF record for the group.
    """    
    def __init__(self, groupName: str, domainName: str, domainNameSuffix: str, users: LdifUser):
        """Initialize an LDIF group record.

        Only stores the given values in the instance attributes; no validation is done.

        Args:
            groupName (str): The name of the group (cn).
            domainName (str): The domain name (first dc component).
            domainNameSuffix (str): The domain name suffix (second dc component).
            users (list[LdifUser]): The users that are members of the group.
        Returns:
            None
        Raises:
            None. (the values are only stored, nothing can fail)
        """
        self.groupName: str = groupName
        self.domainName = domainName
        self.domainNameSuffix = domainNameSuffix
        self.users: LdifUser = users
        pass

    def getGroupName(self):
        """Return the name of the group.

        Args:
            None
        Returns:
            str: The group name stored in the groupName attribute.
        Raises:
            None. (simple attribute access)
        """
        return self.groupName

    def formatLdifRecord(self):
        """Format the group as an LDIF record.

        Each member user is written as a "member: uid=<user>,dc=<domain>,dc=<suffix>" line.

        Args:
            None
        Returns:
            str: The multi-line LDIF text of the group, each line ending with a newline.
        Raises:
            TypeError: If groupName, domainName or domainNameSuffix is not a str, or if users is not iterable (None).
            AttributeError: If an element of users has no getUserName() method.
        """
        baseDomain = "dc="+self.domainName+",dc="+self.domainNameSuffix
        record = "dn: cn="+self.groupName+","+baseDomain+"\n"
        record += "objectClass: groupOfNames\n"
        record += "objectClass: top\n"
        record += "cn: "+self.groupName+"\n"
        for user in self.users:
            record += "member: uid="+user.getUserName()+","+baseDomain+"\n"

        return record

class UserRangeForGroup:
    """
    Represents a user range for a specific group.

    Attributes:
        groupName (str): The name of the group.
        lowRange (int): The lower range of the user.
        highRange (int): The higher range of the user.

    Methods:
        __init__(groupName: str, lowRange: int, highRange: int): Initializes the UserRangeForGroup object with the given parameters.
    """    
    def __init__(self, groupName: str, lowRange: int, highRange: int):
        """Initialize a user range for a group.

        Only stores the given values in the instance attributes; no validation is done.

        Args:
            groupName (str): The name of the group.
            lowRange (int): The lower bound of the user range.
            highRange (int): The upper bound of the user range.
        Returns:
            None
        Raises:
            None. (the values are only stored, nothing can fail)
        """
        self.groupName = groupName
        self.lowRange = lowRange
        self.highRange = highRange

class LdifGenerator:
    """
    LdifGenerator is a class for generating LDIF records for users and groups.

    Attributes:
        domainName (str): The domain name.
        domainNameSuffix (str): The domain name suffix.
        userPrefix (str): The user prefix.
        userPassword (str): The user password.
        allUsers (LdifUser): A list of LdifUser objects.
        allGroups (LdifGroup): A list of LdifGroup objects.
        allGroupsByName (dict): A dictionary of LdifGroup objects by name.
        listOfUserRangesForGroups (UserRangeForGroup): A list of user ranges for groups.
        gidNumber (int): The group ID number.
        uidNumber (int): The user ID number.

    Methods:
        createUsers(totUsers: int) -> None: Creates users based on the total number of users.
        rangeOfUsers(offset: int, totUsers: int) -> LdifUser: Returns a range of users based on the offset and total number of users.
        createGroup(groupName: str, offset: int, totUsers: int) -> None: Creates a group with the specified name, offset, and total number of users.
        buildGroupInfo(ldifDomain: str, ldifGroupsInfo: str, ldifAllUsersGroupPrefix: str) -> None: Builds group information based on the LDIF domain, groups info, and all users group prefix.
        generateLdif(_fullOutputPath: str) -> None: Generates LDIF records and writes them to a file or prints them to the console.
        generateUserCredentials(_fullOutputPath: str) -> None: Generates user credentials and writes them to a file or prints them to the console.
    """    
    def __init__(self, domainName: str, domainNameSuffix: str, userPrefix: str, userPassword: str):
        """Initialize the generator with empty user and group collections.

        The gidNumber is set to 5555 and the uidNumber base to 12340000.

        Args:
            domainName (str): The domain name (first dc component).
            domainNameSuffix (str): The domain name suffix (second dc component).
            userPrefix (str): The prefix of the generated user names (the user index is appended).
            userPassword (str): The password assigned to every generated user.
        Returns:
            None
        Raises:
            None. (the values are only stored, nothing can fail)
        """
        self.domainName: str  = domainName
        self.domainNameSuffix = domainNameSuffix
        self.allUsers: LdifUser = []
        self.allGroups: LdifGroup = []
        self.allGroupsByName: dict = dict()
        self.listOfUserRangesForGroups: UserRangeForGroup = []
        self.userPrefix = userPrefix
        self.userPassword = userPassword
        self.gidNumber = 5555
        self.uidNumber = 12340000

    def createUsers(self, totUsers: int):
        """Create the users and append them to allUsers.

        Users are named userPrefix + index, with index from 1 to totUsers, and get uidNumber base + index.

        Args:
            totUsers (int): The total number of users to create; values lower than 1 create no user.
        Returns:
            None
        Raises:
            TypeError: If totUsers is not an int, or userPrefix is not a str.
        """
        for userIdx in range(1, totUsers + 1):
            self.allUsers.append(LdifUser(self.userPrefix+str(userIdx), self.userPassword, self.domainName, self.domainNameSuffix, self.uidNumber+userIdx, self.gidNumber))

    def rangeOfUsers(self, offset: int, totUsers: int):
        """Return a slice of the created users.

        Negative offset and totUsers are treated as 0; the slice is clipped to the available users.

        Args:
            offset (int): The index of the first user of the range (0-based).
            totUsers (int): The number of users in the range.
        Returns:
            list[LdifUser]: The users in the requested range (possibly empty).
        Raises:
            TypeError: If offset or totUsers is not a number.
        """
        offset = max(offset, 0)
        # slicing clips to the available users
        return self.allUsers[offset:offset + max(totUsers, 0)]

    def createGroup(self, groupName: str, offset: int, totUsers: int):
        """Create a group with a range of users and register it.

        The group is appended to allGroups and stored in allGroupsByName (replacing any group with the same name).

        Args:
            groupName (str): The name of the group.
            offset (int): The index of the first user of the group (0-based).
            totUsers (int): The number of users in the group.
        Returns:
            None
        Raises:
            TypeError: If offset or totUsers is not a number.
        """
        users = self.rangeOfUsers(offset, totUsers)
        group: LdifGroup = LdifGroup(groupName, self.domainName, self.domainNameSuffix, users)
        self.allGroups.append(group)
        self.allGroupsByName[groupName] = group

    def buildGroupInfo(self, ldifDomain: str, ldifGroupsInfo : str, ldifAllUsersGroupPrefix: str):
        """Create the all-users group and the groups described by the groups definition string.

        The definition has the format "[GroupName:userOffset:totNextUsers] | [GroupName:userOffset:totNextUsers]"; blanks are ignored. Offset and total that are not integers are handled as 0. A segment with more than one bracket pair prints an error message but is still processed. A duplicate group name prints an error and terminates the process.

        Args:
            ldifDomain (str): The domain name, appended to the all-users group name.
            ldifGroupsInfo (str): The groups definition string.
            ldifAllUsersGroupPrefix (str): The prefix of the group containing all users.
        Returns:
            None
        Raises:
            SystemExit: If a group name is duplicated.
            AttributeError: If ldifGroupsInfo is None (or not a str).
            TypeError: If ldifAllUsersGroupPrefix or ldifDomain is not a str.
        """
        self.createGroup(ldifAllUsersGroupPrefix+"-"+ldifDomain, 0, len(self.allUsers))

        ldifGroupsInfo = ldifGroupsInfo.strip()
        ldifGroupsInfo = ldifGroupsInfo.replace(" ", "")
        segments = ldifGroupsInfo.split("|")
        for segment in segments:
            if segment.count("[") > 1 or segment.count("]") > 1:
                print("ERROR: missing separator for: "+segment)
            
            segment = segment.removeprefix("[")
            segment = segment.removesuffix("]")
            groupData = segment.split(":")
            groupName = groupData[0]
            if groupName in self.allGroupsByName:
                print("ERROR: duplicate group name: "+groupName)
                sys.exit()

            groupUserOffset = 0
            groupUserTot = 0
            items = len(groupData)
            if (items > 1):
                try:
                    groupUserOffset = int(groupData[1])
                    if (items > 2):
                        groupUserTot = int(groupData[2])
                except ValueError:
                    groupUserOffset = 0
                    groupUserTot = 0

            self.createGroup(groupName, groupUserOffset, groupUserTot)

    def generateLdif(self, _fullOutputPath):
        """Write the LDIF records of all users and groups to a file or to the console.

        The file is written with the "version: 1" header and CRLF line separators. A summary line is always printed.

        Args:
            _fullOutputPath (str | None): The full path of the output file; if None the records are printed to the console.
        Returns:
            None
        Raises:
            OSError: If the output file cannot be opened or written (e.g. FileNotFoundError, PermissionError).
            TypeError: If a record contains non-str values (see formatLdifRecord).
        """
        if _fullOutputPath != None:
            with open(_fullOutputPath, "w") as f:
                f.write("version: 1\r\n\r\n")
                for record in self.allUsers + self.allGroups:
                    f.write(record.formatLdifRecord())
                    f.write("\r\n")
        else:
            print("\n\n===== LDIF RECORDS =====\n\n")
            for user in self.allUsers:            
                print(user.formatLdifRecord())
            for group in self.allGroups:            
                print(group.formatLdifRecord())
        print("\n\nGenerated "+str(len(self.allUsers))+" users and "+str(len(self.allGroups))+" groups")

    def generateUserCredentials(self, _fullOutputPath):
        """Write the credentials (NAME,PASSWORD,EMAIL CSV) of all users to a file or to the console.

        A summary line is always printed.

        Args:
            _fullOutputPath (str | None): The full path of the output file; if None the credentials are printed to the console.
        Returns:
            None
        Raises:
            OSError: If the output file cannot be opened or written (e.g. FileNotFoundError, PermissionError).
            TypeError: If a user name or password is not a str.
        """
        if _fullOutputPath != None:
            with open(_fullOutputPath, "w") as f:
                f.write("NAME,PASSWORD,EMAIL\r\n")
                for user in self.allUsers:
                    f.write(user.userName+","+user.password+",none@nowhere.net\r\n")
        else:
            print("\n\n===== USER CREDENTIALS =====\n\n")
            print("NAME,PASSWORD,EMAIL")
            for user in self.allUsers:            
                print(user.userName+","+user.password+",none@nowhere.net"+"\n")
        print("\n\nGenerated "+str(len(self.allUsers))+" set of credentials")

def createLdif(argv):
    """Create the LDIF file and the users credentials file from a configuration file.

    Parses the command line options -c/--config (LDIF configuration file), -l/--ldif (output LDIF file) and -u/--users (output credentials file), loads the configuration, creates users and groups and generates the outputs. Without -l or -u the output is printed to the console. If argv is None or the options cannot be parsed, a usage error message is printed and nothing is generated.

    Args:
        argv (list[str] | None): The command line arguments (without the program name).
    Returns:
        None
    Raises:
        TypeError: If the -c option is missing (open(None)) or configuration values are not str.
        OSError: If the configuration file or an output file cannot be opened (e.g. FileNotFoundError).
        AttributeError: If a required configuration key (e.g. LDIF_USERS_TOTAL, LDIF_GROUPS) is missing (None value).
        ValueError: If LDIF_USERS_TOTAL is not an integer.
        SystemExit: If a group name is duplicated in the groups definition.
    """
    ok = False
    if argv != None:
        ldifCfg : bawLdif.LdifConfiguration = bawLdif.LdifConfiguration()
        cmdLineMgr = clpm.CommandLineParamsManager()
        cmdLineMgr.builDictionary(argv, "c:l:u:", ["config=", "ldif=", "users="])
        if cmdLineMgr.isExit() == False:
            ok = True
            _fullPathLdifCfg = cmdLineMgr.getParam("c", "config")
            _fullOutputPathLdif = cmdLineMgr.getParam("l", "ldif")
            _fullOutputPathUsersCredentials = cmdLineMgr.getParam("u", "users")
            ldifCfg.loadConfiguration(_fullPathLdifCfg)
            ldifCfg.dumpValues()

            ldifDomain = ldifCfg.getValue(ldifCfg.keyLDIF_DOMAIN_NAME)
            ldifDomainSuffix = ldifCfg.getValue(ldifCfg.keyLDIF_DOMAIN_NAME_SUFFIX)
            ldifUserPrefix = ldifCfg.getValue(ldifCfg.keyLDIF_USER_PREFIX)
            ldifUserPassword = ldifCfg.getValue(ldifCfg.keyLDIF_USER_PASSWORD)
            ldifUserTotal = int(ldifCfg.getValue(ldifCfg.keyLDIF_USERS_TOTAL).strip())
            ldifGroupsInfo = ldifCfg.getValue(ldifCfg.keyLDIF_GROUPS)
            ldifAllUsersGroupPrefix = ldifCfg.getValue(ldifCfg.keyLDIF_GROUP_ALL_USER_PREFIX)

            ldifGenerator: LdifGenerator = LdifGenerator(ldifDomain, ldifDomainSuffix, ldifUserPrefix, ldifUserPassword)
            ldifGenerator.createUsers(ldifUserTotal)
            ldifGenerator.buildGroupInfo(ldifDomain, ldifGroupsInfo, ldifAllUsersGroupPrefix)

            ldifGenerator.generateLdif(_fullOutputPathLdif)
            ldifGenerator.generateUserCredentials(_fullOutputPathUsersCredentials)

    if ok == False:
        print("Wrong arguments, use -l 'filename' param to specify ldif configuration file")

def main(argv):
    """Script entry point: set up logging and generate the LDIF files.

    Sets the 'root' logger level to INFO and calls createLdif.

    Args:
        argv (list[str]): The command line arguments (without the program name).
    Returns:
        None
    Raises:
        TypeError: See createLdif (e.g. missing -c option).
        OSError: See createLdif (configuration or output file not accessible).
        AttributeError: See createLdif (missing configuration key).
        ValueError: See createLdif (LDIF_USERS_TOTAL not an integer).
        SystemExit: See createLdif (duplicate group name).
    """
    logger = logging.getLogger('root')
    logger.setLevel(logging.INFO)    
    createLdif(argv)

if __name__ == "__main__":
    main(sys.argv[1:])
