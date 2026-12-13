"""Record the short film routes at both temporal resolutions for flash checks.

Optional after the cold rebuild. All runs use the same binary and media as
video18. Only the frequency of GS readback differs from the original films.
"""
import sys
import video18


def include():
    names = [label.split('-')[0] for _, _, label in video18.pairs('films')]
    assert len(set(names)) == len(names) == 19
    assert set(video18.EACH) - set(names) == {'tangle'}
    video18.EACH.extend(name for name in names if name not in video18.EACH)
    assert len(video18.EACH) == 20


def main(commands):
    include()
    for part in commands:
        if part == 'capture':
            video18.native()
        elif part == 'encode':
            video18.process('native')
        elif part == 'motion':
            import motion18
            for key in ('native', 'films'):
                motion18.run(key)
            motion18.report()
        else:
            raise ValueError(part)


if __name__ == '__main__':
    main(sys.argv[1:])
