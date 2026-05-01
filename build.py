import os, sys, shutil, random, string,zipfile
from datetime import datetime
from pathlib import Path
from buildutils import printf, printh, readJSON
from dataclasses import dataclass



BUILD_START = datetime.now()
BUILD_JSON = Path.cwd() / "build.json"
debugging = False
@dataclass
class Config:
    buildDir: Path 
    sourceDir:  Path 
    fileName: str 
    zipCompression: int
    version: str
    exclude: list[str] 
    #obfuscation stuff
    obfuscateFileNames: dict[str]
    obfuscateJBeam: bool
    obfuscateLUA: bool 
    flatten: bool
    flattenExtensions: tuple[str] 
    @property
    def excludedExtensions(self) -> tuple[str]:
        """Extract file extensions from exclude list (items with *)"""
        extensions = []
        for item in self.exclude:
            if "*" in item:
                extensions.append(item.replace("*", ""))
        return tuple(extensions)
    
    @classmethod
    def createConfig(cls, json_data: dict):
        global debugging
        c = json_data.get("config", {})
        
        obfuscateNames = c.get("obfuscateFileNames", {})
        obfuscateDict = {
            "jbeam": obfuscateNames.get("jbeam", False),
            "dae": obfuscateNames.get("dae", False),
            "materials.json": obfuscateNames.get("materials.json", False)
        }
        # not saving it in the object so the debug function only needs the message parameter
        debugging=c.get("debug", False)

        return cls(
            buildDir=Path(c.get("buildDir", "build")),
            sourceDir=Path(c.get("sourceDir", ".")),
            fileName=c.get("fileName", "output"), 
            zipCompression=c.get("zipCompression", 6),
            version=c.get("version", "0.0.0"),
            exclude=c.get("exclude", []),
            obfuscateFileNames=obfuscateDict,
            obfuscateJBeam=c.get("obfuscateJBeam", False),
            obfuscateLUA=c.get("obfuscateLUA", False),
            flatten = c.get("flatten",False),
            flattenExtensions = tuple(c.get("flattenExtensions", []))

        )

    

# ======================================
# HELPER FUNCTIONS
# ======================================
def permissions_fix(func, path):
    """Error handler for Windows readonly files"""
    os.chmod(path, 0o777)
    func(path)

def debug(message:str):
    if debugging == True:
        printf(message,"DEBUG")

def getExcludedFileExtensions(elements: list[str]):
    """Get Excluded File Exstensions from List of Paths
    Args:
        elements (list): Mixed list of files, paths and extensions
    Returns:
        tuple: Excluded File Extensions
    
    """
    extensions = []
    for element in elements:
        element = str(element)
        if "*" in element:
            extensions.append(element.replace("*", ""))  # Use append()
    return tuple(extensions) # convert to tuple because function used to filter can only handle tuples and not lists



# ======================================
# MAIN FUNCTIONS
# ======================================
def main():
    printh("Lichi's Mod Builder")
    printf("Starting Mod Builder")

    # Call Functions
    buildFile = readJSON("build.json")
    CONF = Config.createConfig(buildFile)


    copyFiles(CONF)
    obfuscateFiles(CONF)
    generateBuildInfo(CONF)
    exportBuild(CONF)

    # Do Pretty thing
    totalTime = f"{(datetime.now() - BUILD_START).total_seconds():.2f}s"
    printf(f"Build complete in {totalTime}","SUCCESS")


def copyFiles(CONF: Config):
    """
    Copies files from source directory to build directory.
    Excludes files and directories specified in config.exclude.
    """
    printf(f"Copying files to '{CONF.buildDir}' directory.")
    
    # Setup 
    buildPath = Path(CONF.buildDir)
    sourcePath = Path(CONF.sourceDir).resolve()
    
    # DON'T resolve - keep as relative paths for comparison
    excludedPaths = {
        Path(path) 
        for path in CONF.exclude 
        if "*" not in path  # Skip glob patterns (handled by excludedExtensions)
    }

    excludedCount = 0
    copiedCount = 0
    flattenedCount = 0
    if buildPath.exists():
        printf(f"Directory '/{CONF.buildDir}' exists, clearing it...", "WARN")
        shutil.rmtree(buildPath, onexc=permissions_fix)
    
    try:
        buildPath.mkdir(parents=True, exist_ok=True)
    except Exception as e:
        printf(f"An error occurred: {e}", "ERROR")
        sys.exit(1)
    
    # Walk through all files in source directory
    for filePath in sourcePath.rglob('*'):
        # Skip if it's not a file
        if not filePath.is_file():
            continue
        
        # Calculate relative path for comparison
        relativePath = filePath.relative_to(sourcePath)
        
        # Check if file or any parent directory is excluded
        if isExcluded(relativePath, excludedPaths, CONF):
            excludedCount += 1
            continue
        
        # Calculate destination path (flatten if necesary)
        debug("Original Path: " + str(relativePath) )
        finalPath = relativePath # set final to relative in case it doesnt need processing
        if str(relativePath).startswith("vehicles") and relativePath.name.endswith(CONF.flattenExtensions):
            pathParts = relativePath.parts
            #pathParts[0] = vehicles, pathParts[1] = vehname
            finalPath = Path(pathParts[0] , pathParts[1] , relativePath.name)
            debug("Flattened Path: " + str(finalPath) )
            flattenedCount +=1

        destPath = buildPath / finalPath
        
        # Create parent directories if needed
        destPath.parent.mkdir(parents=True, exist_ok=True)
        
        # Copy file and set timestamp
        shutil.copy2(filePath, destPath)
        os.utime(destPath, (BUILD_START.timestamp(), BUILD_START.timestamp()))
        copiedCount += 1
    
    printf(f"File Copying complete. {copiedCount} Copied, {excludedCount} Excluded, {flattenedCount} Flattened.", "SUCCESS")

def generateBuildInfo(CONF: Config):
    buildTime = f"{(datetime.now() - BUILD_START).total_seconds():.2f}s"

    buildInfo = f"""Mod '{CONF.fileName}.zip'  v{CONF.version}
\nBuilt on {datetime.now().strftime("%d/%m/%Y %H:%M:%S")} - completed in {buildTime}.
\nMod by Lichi, do not redistribute without permission.
\n© 2021 - {BUILD_START.year} Lichi - All Rights Reserved."""

    filePath = Path(CONF.buildDir) / "info"
    filePath.parent.mkdir(parents=True, exist_ok=True)  # ensure dir exists
    filePath.write_text(buildInfo)


def isExcluded(path: Path, excludedPaths: set, CONF: Config) -> bool:
    """Check if a file should be excluded (using relative paths)"""
    
    # Check extensions
    if path.name.endswith(CONF.excludedExtensions):
        return True
    
    # Check exact file match
    if path in excludedPaths:
        return True
    
    # Check if any parent directory is excluded
    for parent in path.parents:
        if parent in excludedPaths:
            return True
    
    return False

def exportBuild(CONF: Config):
    """Exports build to a zip file and then removes the temporary config.buildDir directory"""
    # Create ZIP file
    zipFile = Path(CONF.fileName).with_suffix(".zip")
    printf(f"Starting build export.")


    if zipFile.exists():
        printf(f"File '{zipFile}' exists, removing it...", "WARN")
        zipFile.unlink()
    
    compression = CONF.zipCompression
    printf(f"Zip file will use level {compression} compression.")
    
    if compression > 7:
        printf(f"High compression level may increase build time", "WARN")

    with zipfile.ZipFile(zipFile, 'w', zipfile.ZIP_DEFLATED, compresslevel=compression) as zipf:
        for filePath in CONF.buildDir.rglob('*'):
            if filePath.is_file():
                arcname = filePath.relative_to(CONF.buildDir)
                zipf.write(filePath, arcname)

    printf(f"File '{zipFile}' has been generated.","SUCCESS")

    # Finally, remove the build directory
    shutil.rmtree(CONF.buildDir, onexc=permissions_fix)    

def obfuscateFiles(CONF: Config):
    count = 0
    for extension, shouldObfuscate in CONF.obfuscateFileNames.items():
        if shouldObfuscate:
            count += obfuscateFileNames(extension,32, CONF)
    if count > 0:
        printf(f"File name obfuscating complete. {count} obfuscated.","SUCCESS")

def obfuscateFileNames(suffix: str, charcount: int, CONF:Config):
    """
    Sets the file names to a random 32 character string name

    :param suffix: File format suffix
    :type suffix: str
    """
    filenames = []
    count = 0
    for filePath in Path(CONF.buildDir).rglob('*'):
        if filePath.is_file():
            # only iterate on files with matching suffix
            if not filePath.name.endswith(f".{suffix}"):
                continue

            obfuscatedFilename = f"{''.join(random.choices(string.ascii_letters + string.digits, k=charcount))}.{suffix}"
            filePath.rename(filePath.parent / obfuscatedFilename)
            count += 1
            
    debug(f"{len(filenames)} {suffix.upper()} file names have been obfuscated.")
    return count


# ======================================
# RUN SCRIPT
# ======================================

if __name__ == "__main__":
    main()