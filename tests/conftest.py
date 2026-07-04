# Lightweight test fixtures to stub heavy external DB libraries at import time
import sys
import types

# Provide a fake pymongo module if not installed or to avoid importing real driver during tests
if 'pymongo' not in sys.modules:
    pymongo = types.ModuleType('pymongo')
    # provide a minimal MongoClient placeholder used by app.database import
    class MongoClient:
        def __init__(self, *args, **kwargs):
            # simulate server/connection info storage
            self._d = {}

        def __getitem__(self, name):
            # return a fake database object
            if name not in self._d:
                self._d[name] = _FakeDatabase(name)
            return self._d[name]

        # also support attribute-style access if code uses client.dbname
        def __getattr__(self, name):
            return self.__getitem__(name)

    class _FakeDatabase:
        def __init__(self, name):
            self._name = name
            self._collections = {}

        def __getitem__(self, coll_name):
            if coll_name not in self._collections:
                self._collections[coll_name] = _FakeCollection(coll_name)
            return self._collections[coll_name]

        def __getattr__(self, coll_name):
            return self.__getitem__(coll_name)

    class _FakeCollection:
        def __init__(self, name):
            self._name = name

        def find_one(self, *args, **kwargs):
            return None

        def insert_one(self, *args, **kwargs):
            class R: pass
            return R()

        def update_one(self, *args, **kwargs):
            class R: pass
            return R()

    pymongo.MongoClient = MongoClient
    sys.modules['pymongo'] = pymongo

# Provide a fake bson module and tz_util used by some pymongo internals
if 'bson' not in sys.modules:
    bson = types.ModuleType('bson')
    tz_util = types.ModuleType('bson.tz_util')
    # minimal utc object
    tz_util.utc = None
    # minimal ObjectId implementation used by app code during tests
    class ObjectId:
        def __init__(self, v=None):
            self._v = v or 'fake-object-id'
        def __str__(self):
            return str(self._v)
        def __repr__(self):
            return f"ObjectId({self._v!r})"
    bson.ObjectId = ObjectId
    sys.modules['bson'] = bson
    sys.modules['bson.tz_util'] = tz_util

# Also stub bson.timestamp if any code imports it
if 'bson.timestamp' not in sys.modules:
    ts = types.ModuleType('bson.timestamp')
    ts.Timestamp = object
    sys.modules['bson.timestamp'] = ts
