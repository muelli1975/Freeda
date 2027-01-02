from pathlib import Path
import json
import sys
from release_support import prepare
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from freeda import __version__
package = Path(sys.argv[1])
commit = prepare(ROOT, package)
(package/"BUILD_INFO.json").write_text(json.dumps({"commit":commit,"version":__version__,
    "python":sys.version,"platform":sys.platform},indent=2)+"\n")
