"""Tests de génération et de validation du jeu des couleurs."""
import random

from core.scene_manager import SceneManager
from core.settings import Settings
from games.colors_config import SHAPES
from games.colors_game import ColorsGame


def make_game(seed: int = 0) -> ColorsGame:
    return ColorsGame(Settings(), SceneManager(), rng=random.Random(seed))


def test_target_matching_uses_only_the_requested_attributes() -> None:
    game = make_game()
    colors = list(game.difficulty.palette)
    pairs = [(color, shape) for color in colors for shape in SHAPES]
    cards = game._layout_cards(pairs)
    assert {(card.color_name, card.shape) for card in cards} == set(pairs)

    for color in colors:
        game._target_kind = "color"
        game._target_color = color
        game._target_shape = ""
        color_matches = [card for card in cards if game._matches_target(card)]
        assert len(color_matches) == len(SHAPES)
        assert all(card.color_name == color for card in color_matches)

    for shape in SHAPES:
        game._target_kind = "shape"
        game._target_color = ""
        game._target_shape = shape
        shape_matches = [card for card in cards if game._matches_target(card)]
        assert len(shape_matches) == len(colors)
        assert all(card.shape == shape for card in shape_matches)

    game._target_kind = "combination"
    for color, shape in pairs:
        game._target_color = color
        game._target_shape = shape
        combination_matches = [card for card in cards if game._matches_target(card)]
        assert len(combination_matches) == 1
        assert combination_matches[0].color_name == color
        assert combination_matches[0].shape == shape


def test_each_round_has_a_valid_target_and_no_duplicate_combinations() -> None:
    game = make_game(17)
    seen_deals = set()

    for _ in range(40):
        pairs = [(card.color_name, card.shape) for card in game._cards]
        assert len(pairs) == len(set(pairs))
        assert all(color in game.difficulty.palette for color, _ in pairs)
        assert all(shape in SHAPES for _, shape in pairs)
        assert any(game._matches_target(card) for card in game._cards)
        if game._target_kind == "combination":
            assert sum(game._matches_target(card) for card in game._cards) == 1
        seen_deals.add(tuple(pairs))
        game._start_round()

    assert len(seen_deals) > 1
