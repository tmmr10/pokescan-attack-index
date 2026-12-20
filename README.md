# pokescan-attack-index

A lookup table from Pokémon TCG attack and ability names (all languages) to TCGdex card ids.
`attack_index.json` is rebuilt weekly by a GitHub Action from the open
[TCGdex cards database](https://github.com/tcgdex/cards-database).

Format: `cards` is a list of TCGdex card ids; `attacks` maps a normalised name
(NFKC, lower case, letters and digits only) to positions in `cards`.

## Data source and licence

The card data comes from TCGdex, published under the MIT License:

> Copyright (c) 2021 TCGdex. Permission is hereby granted, free of charge, to any person
> obtaining a copy of this software and associated documentation files … The above copyright
> notice and this permission notice shall be included in all copies or substantial portions
> of the Software.

Full text: https://github.com/tcgdex/cards-database/blob/master/LICENSE

The build script in this repository is MIT licensed as well (see `LICENSE`).
Pokémon and all card names are trademarks of Nintendo, The Pokémon Company and Game Freak.
This project is not affiliated with them.
