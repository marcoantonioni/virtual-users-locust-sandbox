"""
https://opensource.org/license/mit/
MIT License

Author: Antonioni Marco

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""

import csv
import bawsys.bawSystem as bawSys

#--------------------------------------------
def setupTaskSubjects( fullPathNameTaskSubjects ):
    """Load the task subjects from a CSV file.

    The CSV file must have the columns TASK_SUBJECTS and SUBJECT_TEXT.

    Args:
        fullPathNameTaskSubjects (str): Full path name of the task subjects CSV file.
    Returns:
        dict: Task subjects by id, {taskSubjectId (str): {'taskSubjectId': str, 'taskSubjectText': str}}.
    Raises:
        OSError: if the file cannot be opened (e.g. FileNotFoundError, PermissionError).
        UnicodeDecodeError: if the file content cannot be decoded.
        csv.Error: if the CSV content is malformed.
        AttributeError: if a CSV cell contains a non-string value (e.g. a row with too many fields).
    """
    # print("Loading TS from: %s", fullPathNameTaskSubjects)
    
    ts = dict()
    with open(fullPathNameTaskSubjects,'r') as data:
        for item in csv.DictReader(data, skipinitialspace=True, delimiter=','):
            taskSubjectId = bawSys.preparePropertyItem(item, 'TASK_SUBJECTS')
            taskSubjectText = bawSys.preparePropertyItem(item, 'SUBJECT_TEXT')
            item = {'taskSubjectId': taskSubjectId, 'taskSubjectText': taskSubjectText}
            ts[taskSubjectId] = item
            # print("taskSubjectId ["+taskSubjectId+"] taskSubjectText ["+taskSubjectText+"]")    
    return ts

def setupUserTaskSubjects( fullPathNameUserTaskSubjects ):
    """Load the task subjects assigned to each user from a CSV file.

    The CSV file must have the column USER (a single user or a range such as 'user1..user10') and the columns TSN1, TSN2, ... with the task subject ids of the user. Rows without user are skipped.

    Args:
        fullPathNameUserTaskSubjects (str): Full path name of the user task subjects CSV file.
    Returns:
        dict: Task subject ids by user, {userId (str): list[str]}.
    Raises:
        OSError: if the file cannot be opened (e.g. FileNotFoundError, PermissionError).
        UnicodeDecodeError: if the file content cannot be decoded.
        csv.Error: if the CSV content is malformed.
        TypeError: if the file is empty (no header row).
        AttributeError: if a CSV cell contains a non-string value (e.g. a row with too many fields).
        SystemExit: if a user range definition is not valid (see bawSystem.expandUserNames()).
    """
    # print("Loading US-TS from: %s", fullPathNameUserTaskSubjects)
    uts = dict()
    with open(fullPathNameUserTaskSubjects,'r') as data:
        dictReader = csv.DictReader(data, skipinitialspace=True, delimiter=',')
        fieldNamesCount = len(dictReader.fieldnames)
        for item in dictReader:
            userId = bawSys.preparePropertyItem(item, 'USER')
            if userId != None and userId != "":
                usersList = bawSys.expandUserNames( userId )
                taskSubjects = []
                for idx in range(fieldNamesCount-1):
                    taskSubjectText = bawSys.preparePropertyItem(item, "TSN"+str(idx+1))
                    if taskSubjectText != None:
                        taskSubjects.append(taskSubjectText)

                for uid in usersList:
                    uts[uid] = taskSubjects
    return uts

def createUserSubjectsDictionary(userTaskSubjects, taskSubjects):
    """Build the dictionary of task subject texts of each user.

    Task subject ids that are not found in taskSubjects are ignored.

    Args:
        userTaskSubjects (dict): Task subject ids by user, as returned by setupUserTaskSubjects().
        taskSubjects (dict): Task subjects by id, as returned by setupTaskSubjects().
    Returns:
        dict: Task subject texts by user, {userId (str): list[str]}.
    Raises:
        AttributeError: if userTaskSubjects or taskSubjects are not dictionaries.
        TypeError: if a list of task subject ids is not iterable.
    """
    usd = dict()
    for userId, tsList in userTaskSubjects.items():
        taskTexts = []
        for k in tsList:
            subject = taskSubjects.get(k)
            if subject != None:
                taskTexts.append(subject["taskSubjectText"])
        usd[userId] = taskTexts
    return usd

class BpmUserSubjects:
    """Holder of the task subject texts of each user.

    Attributes:
        userSubjectsDictionary (dict): Task subject texts by user, {userId (str): list[str]}; None until setDictionary() is called.
    """
    userSubjectsDictionary : dict = None

    def setDictionary(self, dictionary):
        """Set the user subjects dictionary.

        Args:
            dictionary (dict): Task subject texts by user, as returned by createUserSubjectsDictionary().
        Returns:
            None
        Raises:
            None. (only assigns an attribute)
        """
        self.userSubjectsDictionary = dictionary

    def getDictionary(self):
        """Return the user subjects dictionary.

        Args:
            None
        Returns:
            dict: Task subject texts by user, or None if it was not set.
        Raises:
            None. (plain attribute access)
        """
        return self.userSubjectsDictionary

#----------------------------------
"""

def main():
    #tasks_subjects = setupTaskSubjects("./configurations/TS-TEST1.csv")
    #user_task_subjects = setupUserTaskSubjects("./configurations/US-TS-TEST1.csv")
    #userSubjectsDictionary = createUserSubjectsDictionary(user_task_subjects, tasks_subjects)
    #print(userSubjectsDictionary)

    print( usersRange( "vuxuser1..vuxuser100" ) )
    print( usersRange( "vuxuser24..vuxuser32" ) )
    print( usersRange( "vuxuser43" ) )
    print( usersRange( "vuxuser10..vuxser3" ) )
    print( usersRange( "vuxuser1..vuuser100" ) )

if __name__ == "__main__":
    main()

"""
