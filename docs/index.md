# yyc-library-review

An aggregation of your data in Calgary Public Library

## Caveat

This aggregation only considers books that have been tagged as **Completed**. Therefore, the date reflects the time when a book was moved to the [**Completed Shelf**](https://calgary.bibliocommons.com/collection/show/my/library/completed) collection, not the actual time when you finished reading it.

![Caveat](./caveat.png)

To ensure higher accuracy, it is best practice to tag your returned books as soon as possible.

## Example

![Example 1](./example1.png)

> Word Cloud of Titles
> ![Example 2](./example2.png)

## How to use

First, grab the repository

    git clone https://github.com/zehengl/yyc-library-review.git
    cd yyc-library-review

Second, create a `.env` file to configure the [Calgary Public Library][1] account.

    touch .env

```text
cpl_username=...
cpl_password=...
```

Then, install and execute

    python -m venv .venv
    .venv\Scripts\activate
    python -m pip install -U pip
    pip install -r requirements.txt
    python extract.py

[1]: https://calgarylibrary.ca
