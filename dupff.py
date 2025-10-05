#! python3
#
# Duplicate file finder single-shot interactive console util
#
# Only Windows specific
# Uses wildcards
# SHA-1 hash is used
#
# Syntax:
# dupff --help
# dupff [--hash=<algorithm>] <paths...>
#
# Options:
# --hash - hash algorithm
#     variants: MD5 (default), SHA1, SHA256, CRC32
#
# Program logic:
# - all target files, which correspond to the specified wildcard, are counted;
# - files are parsed, their sizes and contents hashes (digests) are saved;
# - files are compared to each other, using their sizes and hashes;
# - for each coinsidence between two or more files, an action is offered.
#
# Return code is either zero (if done in full or if help is requested), or -1
#   (in case of an error)
# If duplicate arguments are specified, only the recent argument is honored
# Symbolic links are skipped
#
# TODO:
# - dry run with printing instead of deletion
# - apply concurrency with async-await
# - implement an option to delete empty files ("--delete-empty-files",
#     "--skip-empty-files")
# - implement an option to delete empty directories on all duplicates resolved
# - implement an option to move duplicates to the trash bin instead of
#     removing them instantly
# - implement a report file ("--report-file=<path>")
#
# ### TODO:
# ### - check if a file or a directory is accessible
# ### - open the duplicate files in Windows explorer
# ### - verbosity
# ### - wildcards, duplicate directories,...
# ### - interactive mode along with the report mode
# ### - number of jobs
# ### - using regexes instead of wildcards
# ### - apply colors for text on handling duplicates (red for removed files
# ###     and directories, green for preserved files and directories, grayish
# ###     for empty directories)
# ### - struct File
# ###   - string FilePath
# ###   - int FileSize
# ###   - byte FileHash[]
# ### - struct Stats
# ###   - int Checked - total number of checked files
# ###   - int Duplicates - number of duplicate files
# ###   - int Deleted - number of deleted files
# ### - confirmation
# ###   - better use Y and N instead of Enter and Escape, since another window
# ###       can get focus
# ### - better use space to select or unselect a file for deletion
# ### - translations
# ### - priority algorithm with automatic removal of duplicate files
# ###   - some path, which is specified before the other path, is a priority
# ###       path anyway, but not sure about duplicates in the only specified
# ###       path, maybe simply ignore
# ### - check file digest (via at least one algorithm) and file size
#
# ### Files:
# ### 1. C:/...
# ### 2. D:/...
#
# ### selection syntax
# ###   format: `<number>` or `<number>-<number>,<number>`
# ###   ignore whitespaces
# ###   space - select or deselect
# ###   dot - go to the next set of duplicates (next conflict)
# ### confirmation before going to the next duplicate is needed anyway - Y/n
# ###   `cls` or several blank new lines between resolution of duplicates
# ###   special warning if all files would be removed
# ###     message: "N files will be deleted, M files will remain untouched"

# pip install Send2Trash

import os, sys
import hashlib
#from os import path
from enum import Enum
from paste.util.multidict import MultiDict
from send2trash import send2trash

class Algo(Enum):
  MD5 = 0
  SHA1 = 1
  SHA256 = 2
  CRC32 = 3

Help = False
SkipEmpty = False
HashAlgo = Algo.MD5
ReportFilePath = 'report.txt'
TargetPaths = list()

# Stats
TotalFileCount = 0
DuplicateFileCount = 0
DuplicateGroupCount = 0
EmptyFileCount = 0
DeletedFileCount = 0

# Texts
ProposalSubstring = '(Y/n)'

# List of files, it is a dictionary from file hash to a tuple of file path and file size
Files = MultiDict()

# List of inaccessible files, it is a list of tuples of file path and warning type
Issues = list()

def parseOptions(args):

  global Help
  global SkipEmpty
  global HashAlgo
  global ReportFilePath
  global TargetPaths

  for arg in args:
    if arg == '--help':
      Help = True
    elif arg == '--delete-empty':
      SkipEmpty = False
    elif arg == '--skip-empty':
      SkipEmpty = True
    elif arg[0:7] == '--hash=':
      value = str(arg[7:]).upper()
      print(value)
      if value == 'MD5':
        HashAlgo = Algo.MD5
      elif value == 'SHA1':
        HashAlgo = Algo.SHA1
      elif value == 'SHA256':
        HashAlgo = Algo.SHA256
      elif value == 'CRC32':
        HashAlgo = Algo.CRC32
      else:
        print('Unexpected hash algorithm: ' + arg[7:])
        sys.exit(-1)
    elif arg[0:14] == '--report-file=':
      ReportFilePath = arg[14:]
    else:
      TargetPaths.append(arg)

  print('Parsed options:')
  print('- help: ' + ('true' if Help else 'false'))
  print('- empty files: ' + ('skip' if SkipEmpty else 'delete'))
  print('- hash alrorithm: ' + str(HashAlgo))
  print('- report file path: ' + ReportFilePath)
  print('- target file paths:')
  for target in TargetPaths:
    print('  - ' + target)

  print('')

  return

def printHelp():

  print('HELP MESSAGE') # ###

  print('')

  return

def hashFile(contents) -> int:

  global HashAlgo

  if HashAlgo == Algo.MD5:
    instance = hashlib.md5()
    instance.update(contents)
    digest = instance.digest()
    return digest
  elif HashAlgo == Algo.SHA1:
    instance = hashlib.sha1()
    instance.update(contents)
    digest = instance.digest()
    return digest
  elif HashAlgo == Algo.SHA256:
    instance = hashlib.sha256()
    instance.update(contents)
    digest = instance.digest()
    return digest
  elif HashAlgo == Algo.CRC32:
    digest = zlib.crc32(contents)
    return digest
  else:
    throw

  return

def parseFile(filepath):

  global TotalFileCount

  size = 0
  digest = 0

  try:

    file = open(filepath, 'rb')
    contents = file.read()
    file.close()

    size = len(contents)
    digest = hashFile(contents)

    TotalFileCount += 1
    #if size == 0:
    #  DeletedFileCount += 1

  except:

    issues.append(tuple(filepath, ...))

  return (size, digest)

def processPath(filepath):

  global Files

  # TODO: make sure '.' and '..' are skipped anyway

  if os.path.isfile(filepath):

    (size, digest) = parseFile(filepath)
    Files.add(digest, (filepath, size))

  elif os.path.isdir(filepath):

    for subpath in os.listdir(filepath):
      processPath(os.path.join(filepath, subpath))

  #elif os.path.islink(filepath): # skip
  #else: # skip

  return

def processPaths():

  #print('Parsed files:')

  for target in TargetPaths:
    processPath(os.path.abspath(target))

  return

def proposeResolution():

  flag = False
  ok = False

  while not ok:

    string = input('Go to the resolution of duplicates? ' + ProposalSubstring + ' ')

    if len(string) == 1 and (string[0] == 'Y' or string[0] == 'y'):
      flag = True
      break
    elif len(string) == 1 and (string[0] == 'n' or string[0] == 'N'):
      break
    else:
      print('Unexpected string, print one letter! ' + ProposalSubstring)

  print('')

  return flag

def printDict():

  global Files

  global DuplicateGroupCount
  global DuplicateFileCount

  #print('Duplicates found:')

  for entry in Files.mixed():

    items = Files.getall(entry)

    if len(items) > 1:

      #print('- group ' + str(DuplicateGroupCount + 1))

      for item in items:

        #print('  - ' + item[0] + ' (' + str(item[1]) + ' bytes)')
        ''

      DuplicateGroupCount += 1
      DuplicateFileCount += (len(items) - 1)

  print('')

  return

def processGroup(items):

  global DeletedFileCount

  selected = []
  stop = False

  count = len(items)

  while True:

    selected = []

    error = False

    string = input('Specify indexes of files you want to remove: ')

    # Dot -> go to the next group
    if string.strip() == '.':
      break

    # Exclamation mark -> stop processing
    if string.strip() == '!':
      stop = True
      break

    substrings = string.split(',')

    #print('SUBSTRINGS 1: ' + str(substrings))

    for i in range(len(substrings)):
      substrings[i] = substrings[i].strip()

    #print('SUBSTRINGS 2: ' + str(substrings))

    for substring in substrings:

      if '-' in substring:

        range_ = substring.split('-')

        #print('RANGE: ' + str(range_))

        if len(range_) != 2:
          error = True
          break

        try:
          lower = int(range_[0])
          upper = int(range_[1])
        except ValueError:
          error = True
          break

        if lower >= upper or lower < 1 or lower >= count or upper < 1 or upper > count:
          error = True
          break

        for value in range(lower, upper + 1):
          if not value in selected:
            selected.append(value)

      else:

        try:
          value = int(substring)
        except ValueError:
          error = True
          break
        if value < 1 or value > count:
          error = True
          break

        if not value in selected:
          selected.append(value)

    #print('SELECTED: ' + str(selected))

    if error:
      print('Unexpected string, print a string in the proper format!')
      continue

    break

  if len(selected) == 0:
    print('WARNING: no files selected!')
  elif len(selected) == count:
    print('WARNING: selected all files!')

  for i in range(count):
    if (i + 1) in selected:
      item = items[i]
      #print('MOVING FILE TO TRASH BIN: ' + item[0])
      send2trash(item[0])
      DeletedFileCount += 1

  print('')

  return stop

def processDict():

  global Files

  groupIndex = 0

  for entry in Files.mixed():

    items = Files.getall(entry)

    if len(items) > 1:

      print('Group ' + str(groupIndex + 1) + ':')

      fileIndex = 0

      for item in items:

        print(str(fileIndex + 1) + ': ' + item[0]) # file path
        print('  ' + str(item[1]) + ' bytes') # file size

        fileIndex += 1

      #print('')

      stop = processGroup(items)

      print('')

      if stop:
        break

      groupIndex += 1

  print('')

  return

def printStats():

  global TotalFileCount
  global DuplicateFileCount
  global DuplicateGroupCount
  global EmptyFileCount
  global DeletedFileCount

  print('Checked ' + str(TotalFileCount) + ' files')
  print('Found ' + str(DuplicateFileCount) + ' duplicate files in ' + str(DuplicateGroupCount) + ' groups')
  print('Found ' + str(EmptyFileCount) + ' empty files')
  print('Deleted ' + str(DeletedFileCount) + ' files')

  print('')

  return

def main(args) -> int:

  global Help

  print('')

  parseOptions(args[1:])

  if Help:

    printHelp()

    return 0

  processPaths()

  #printDict()

  #if proposeResolution():

  processDict()

  printStats()

  return 0

if __name__ == '__main__':
  sys.exit(main(sys.argv))
