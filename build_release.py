import re
import os
import shutil
import subprocess
import time

# --- Configuration ---
MAIN_FILE = "main.py"
SPEC_TEMPLATE = "mOOnster_PhotoSorter_v3.9.1.spec" # Use this as base if it exists, or find any .spec

def get_latest_spec_file():
    specs = [f for f in os.listdir('.') if f.endswith('.spec') and ('mOOnster' in f or 'MoaPic' in f)]
    if not specs:
        return None
    return sorted(specs)[-1]

def increment_version(version_str):
    # version_str example: "3.9.2"
    parts = list(map(int, version_str.split('.')))
    parts[-1] += 1
    return ".".join(map(str, parts))

def main():
    print("🚀 Starting Build Process with Auto-Version Increment...")
    
    # 1. Read main.py to get current version
    if not os.path.exists(MAIN_FILE):
        print(f"Error: {MAIN_FILE} not found.")
        return

    with open(MAIN_FILE, "r", encoding="utf-8") as f:
        content = f.read()

    # Regex to find VERSION = "v3.9.2" or similar
    version_match = re.search(r'VERSION\s*=\s*"v(\d+\.\d+\.\d+)(.*?)"', content)
    if not version_match:
        print("Error: VERSION variable not found in main.py")
        return

    current_version = version_match.group(1)
    suffix = version_match.group(2) # e.g. " (Compact)"
    
    # --- 1.5 Source Code Backup (Requested) ---
    # "main_v3.9.6.py와 같이 파일명에 버전을 붙여 복사본을 생성하고 작업을 시작해 줘."
    # We backup the CURRENT version before updating to the new one.
    backup_file = f"main_v{current_version}.py"
    shutil.copy2(MAIN_FILE, backup_file)
    print(f"✅ Created backup of current version: {backup_file}")
    
    # --- 2. Skip Version Increment (Manual Release) ---
    # new_version = increment_version(current_version)
    new_version = current_version
    print(f"ℹ️  Using Current Version: {new_version}")
    
    # new_version_line = f'VERSION = "v{new_version}{suffix}"'
    # new_content = re.sub(r'VERSION\s*=\s*"v\d+\.\d+\.\d+.*?"', new_version_line, content)
    
    # with open(MAIN_FILE, "w", encoding="utf-8") as f:
    #     f.write(new_content)
    # print(f"✅ Updated {MAIN_FILE} to v{new_version}")

    # --- 3. Prepare Spec File ---
    latest_spec = get_latest_spec_file()
    if not latest_spec:
        print("Error: No .spec file found to use as template.")
        return

    with open(latest_spec, "r", encoding="utf-8") as f:
        spec_content = f.read()

    # Update name in spec file
    new_spec_name = f"MoaPic_v{new_version}"
    spec_content = re.sub(r"name=['\"](mOOnster_PhotoSorter|MoaPic)_v.*?['\"]", f"name='{new_spec_name}'", spec_content)
    
    # [수정] 아이콘 설정 제거 (사용자 요청)
    if "icon=['icon.ico']" in spec_content:
        print("🔧 Removing icon setting from spec...")
        spec_content = spec_content.replace("icon=['icon.ico']", "icon=None")
    elif "icon='icon.ico'" in spec_content:
        print("🔧 Removing icon setting from spec...")
        spec_content = spec_content.replace("icon='icon.ico'", "icon=None")

    # FIX: Remove 'email' from excludes if present (to fix ModuleNotFoundError: No module named 'email')
    # The excludes list looks like: excludes=['matplotlib', ..., 'email', ...]
    if "'email'" in spec_content:
        print("🔧 Removing 'email' from excludes list to fix dependency error...")
        spec_content = spec_content.replace("'email', ", "").replace(", 'email'", "")

    # FIX: Remove 'http' and 'xmlrpc' from excludes (to fix ModuleNotFoundError: No module named 'http')
    if "'http'" in spec_content:
        print("🔧 Removing 'http' from excludes list...")
        spec_content = spec_content.replace("'http', ", "").replace(", 'http'", "")
    
    if "'xmlrpc'" in spec_content:
        print("🔧 Removing 'xmlrpc' from excludes list...")
        spec_content = spec_content.replace("'xmlrpc', ", "").replace(", 'xmlrpc'", "")

    # FIX: Set optimize=0 to fix numpy TypeError: argument docstring of add_docstring should be a str
    if "optimize=2" in spec_content:
        print("🔧 Setting optimize=0 to fix numpy docstring issue...")
        spec_content = spec_content.replace("optimize=2", "optimize=0")
    elif "optimize=1" in spec_content:
        print("🔧 Setting optimize=0 to fix numpy docstring issue...")
        spec_content = spec_content.replace("optimize=1", "optimize=0")
    
    # Save as new spec file
    new_spec_file = f"{new_spec_name}.spec"
    with open(new_spec_file, "w", encoding="utf-8") as f:
        f.write(spec_content)
    print(f"✅ Created spec file: {new_spec_file}")

    # --- 4. Run PyInstaller ---
    print("🔨 Running PyInstaller...")
    
    # Use 'build' folder for temporary artifacts
    timestamp = int(time.time())
    # "PyInstaller 빌드 시 생성되는 모든 임시 파일과 폴더들이 루트 디렉토리가 아닌, 별도의 build 폴더 내부에 차곡차곡 쌓이도록 설정해 줘."
    # e.g. D:\mOOnster_PhotoSorter\build\mOOnster_PhotoSorter_v3.9.6\...
    build_dir = "build"
    if not os.path.exists(build_dir):
        os.makedirs(build_dir)
        
    workpath = os.path.join(build_dir, f"{new_spec_name}_{timestamp}")
    
    cmd = [
        "pyinstaller",
        "--clean",
        "--noconfirm",
        "--distpath", "dist",
        "--workpath", workpath,
        new_spec_file
    ]
    
    result = subprocess.run(cmd, shell=True)
    
    if result.returncode == 0:
        print(f"🎉 Build Success! Executable: dist\\{new_spec_name}.exe")
        # Optional: Cleanup workpath? 
        # User said "build 폴더 내부에 차곡차곡 쌓이도록 설정해 줘" implying maybe keeping them?
        # But usually we clean up. Let's keep the build folder structure but maybe clean the specific timestamped one if desired?
        # "루트 폴더를 깨끗하게 유지해 줘" -> This is key. The build artifacts are in 'build', so root is clean.
        # I will leave the build artifacts in 'build' folder as requested ("쌓이도록").
        
        # Cleanup old spec file (optional, but keeps root clean)
        # Maybe move spec file to build folder too? PyInstaller needs spec file. 
        # We can delete the generated spec file after build since we generate a new one each time.
        try:
            os.remove(new_spec_file)
            print(f"🗑️  Moved/Deleted temp spec file: {new_spec_file}")
        except:
            pass
            
    else:
        print("❌ Build Failed.")

if __name__ == "__main__":
    main()
