import sys


def main() -> None:
    if len(sys.argv) > 1:
        from .cli import run

        run(sys.argv[1:])
    else:
        from .server import main as serve_mcp

        serve_mcp()


if __name__ == "__main__":
    main()
