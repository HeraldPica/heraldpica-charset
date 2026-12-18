# HeraldPica Charset

Build an ordered inventory of characters and verify its identity before loading a classifier. Two inventories with the same characters in different orders assign different meanings to the logits.

Use the inventory shipped with the model. Never sort its entries to make a checksum match.

## Local checks

Use Python 3.11 in a virtual environment.

```sh
python -m pip install -e . pytest
python -m pytest -q tests
```

These checks exercise software behavior. They do not establish production performance.

## License

[Apache License 2.0](LICENSE) applies to the code. External resources are subject to their own terms.

[Explore HeraldPica](https://github.com/HeraldPica/heraldpica)
