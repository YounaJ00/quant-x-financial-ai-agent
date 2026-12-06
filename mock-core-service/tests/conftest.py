import os
import tempfile

READ_KEY = "test-read-key-0123456789"
SYSTEM_KEY = "test-system-key-0123456789"

os.environ["MOCK_CORE_API_KEY"] = READ_KEY
os.environ["MOCK_CORE_SYSTEM_KEY"] = SYSTEM_KEY
os.environ["MOCK_CORE_DB_PATH"] = os.path.join(tempfile.mkdtemp(), "core.db")
