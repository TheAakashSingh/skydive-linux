from skydive_linux.cli import build_parser

def test_browser_command_requires_allow_domain():
    parser=build_parser()
    args=parser.parse_args(["browser-open","https://example.com","--allow-domain","example.com","--confirm"])
    assert args.allow_domain==["example.com"]
    assert args.confirm

def test_observe_desktop_is_explicitly_confirmed():
    parser=build_parser()
    args=parser.parse_args(["observe-desktop","--confirm"])
    assert args.confirm
