"""A person who hears the entrance only through others who speak after them."""

import numpy as np

from chain import Chain
from mesh import RELAY, WORN
from test_chain import BANDS, QUIET
from turns import RelayMap


def test_three_links_against_the_order_of_the_turns_need_news_of_four_rounds():
    """People 2 to 5 speak in this order, and the news goes from 5 to 2: one round for each step."""
    relay_map = RelayMap()
    for node, after in ((1, 0), (2, 1), (3, 1), (4, 1), (5, 1)):
        relay_map.add(node, after)
    margin = np.full((6, 6), -200.0)
    for a, b in ((0, 1), (0, 5), (5, 4), (4, 3), (3, 2)):
        margin[a, b] = margin[b, a] = 60
    heard = {}
    for news_rounds in (3, 4):
        cfg = {**QUIET, "chain": {**QUIET["chain"], "news_rounds": news_rounds}}
        kinds = np.array([RELAY, RELAY, WORN, WORN, WORN, WORN])
        chain = Chain(cfg, BANDS, [margin[None]], kinds, np.ones((1, 6), bool), np.random.default_rng(1), maps=[relay_map])
        rounds = [chain.run_round(np.zeros((1, 6, 1), bool), np.full((1, 6, 1), np.inf), np.zeros((1, 6, 1), bool))[2][0, 2]
                  for _ in range(20)]
        heard[news_rounds] = sum(rounds[5:])
    assert heard == {3: 0, 4: 15}

