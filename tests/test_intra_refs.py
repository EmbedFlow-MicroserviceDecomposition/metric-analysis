"""Unit tests for intra-service reference extraction."""

import pytest

from fyp_cdq.extractors.intra_refs import reference_edges


@pytest.mark.parametrize(
    "files, members, expected",
    [
        (
            {"app/__main__.py": "import app.config as config\nprint(config.x)\n", "app/config.py": "x = 1\n"},
            ["app.__main__", "app.config"],
            [("app.__main__", "app.config")],
        ),
        (
            {"server.go": "package s\ntype Server struct {}\ntype item struct {}\nfunc (s *Server) Get() item { return item{} }\n"},
            ["s.Server", "s.item"],
            [("s.Server", "s.item")],
        ),
        (
            {"src/a.ts": "import { B } from './b';\n", "src/b.ts": "export class B {}\n"},
            ["src/a.ts", "src/b.ts"],
            [("src/a.ts", "src/b.ts")],
        ),
        (
            {"user_repo.rb": "class UserRepo\n  def get; User.new; end\nend\n", "user.rb": "class User\nend\n"},
            ["UserRepo", "User"],
            [("UserRepo", "User")],
        ),
        (
            {"src/a.ts": "import { B } from './b.js';\nimport { C } from './c.mjs';\n", "src/b.ts": "", "src/c.tsx": ""},
            ["src/a.ts", "src/b.ts", "src/c.tsx"],
            [("src/a.ts", "src/b.ts"), ("src/a.ts", "src/c.tsx")],
        ),
        (
            {
                "server.go": "package s\ntype Server struct {}\nfunc Run() { _ = NewStore() }\n",
                "store.go": "package s\ntype Store struct {}\nfunc NewStore() int { return 1 }\n",
            },
            ["s.Server", "s.Store"],
            [("s.Server", "s.Store")],
        ),
        (
            {
                "api.py": "from store import make\nclass Api:\n    pass\ndef run():\n    return make()\n",
                "store.py": "class Store:\n    pass\ndef make():\n    return 1\n",
            },
            ["api.Api", "store.Store"],
            [("api.Api", "store.Store")],
        ),
        (
            {
                "server.go": "package s\ntype Server struct {}\ntype Getter interface {\n Get() int\n}\n"
                             "func (s *Server) Get() int { return 1 }\n",
                "store.go": "package s\ntype Store struct {}\nfunc Get() int { return 1 }\n",
            },
            ["s.Server", "s.Getter", "s.Store"],
            [],
        ),
    ],
)
def test_reference_edges(tmp_path, files, members, expected):
    for name, code in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(code, encoding="utf-8")
    assert reference_edges(tmp_path, members) == expected
