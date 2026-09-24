import pytest

from piano_player.auto_options import choose, normalize


def test_subsets_only_choose_selected_values_and_are_seeded():
    choices = normalize({'style': ['flowing', 'reverie'], 'mode': ['mixolydian', 'lydian'],
                         'meter': ['3/4', '6/8'],
                         'right_hand': ['melody', 'chords'], 'expression': ['0', '1']})
    for seed in range(50):
        assert choose('style', 'auto', choices, seed) in ('flowing', 'reverie')
        assert choose('mode', 'auto', choices, seed) in ('mixolydian', 'lydian')
        assert choose('meter', 'auto', choices, seed) in ('3/4', '6/8')
        assert choose('right_hand', 'auto', choices, seed) in ('melody', 'chords')
        assert choose('expression', 'auto', choices, seed) in (0., 1.)
        assert choose('style', 'auto', choices, seed) == choose('style', 'auto', choices, seed)


def test_defaults_and_explicit_choices_keep_existing_behavior():
    assert choose('blueprint', 'auto', {}, 42) == 'auto'
    assert choose('blueprint', 'auto', normalize({'blueprint': ['developmental_arch', 'refrain']}), 42) == 'auto'
    assert choose('meter', '4/4', normalize({'meter': ['3/4']}), 42) == '4/4'
    assert choose('blueprint', 'auto', normalize({'blueprint': ['ground']}), 42) == 'ground'


@pytest.mark.parametrize('value', [{'meter': []}, {'meter': ['3/4', '3/4']},
                                    {'meter': ['7/8']}, {'unknown': ['x']}])
def test_invalid_subsets_are_rejected(value):
    with pytest.raises(ValueError):
        normalize(value)
