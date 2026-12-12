# %%
import calendar
from urllib.parse import urlparse

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from matplotlib.ticker import MaxNLocator
from selenium.webdriver.common.by import By
from seleniumbase import Driver
from tqdm import tqdm
from unidecode import unidecode
from wordcloud import STOPWORDS, WordCloud

from settings import (
    browser,
    cpl_password,
    cpl_username,
    cutoff_year,
    early_exit,
    max_words,
    move_legend_outside,
    output,
)

# %%
try:
    existing_urls = pd.read_csv(output / "data.csv")["url"].tolist()
except:
    existing_urls = []
existing_urls

# %%
driver = Driver(headless=True, browser=browser)

driver.get("https://calgary.bibliocommons.com/collection/show/my/library/completed")
driver.type("name", cpl_username, by="name")
driver.type("user_pin", cpl_password, by="name")
driver.click('input[name="commit"]')
driver.sleep(20)

try:
    last_page = driver.find_elements('a[data-key="page-link"]')[-1]
    last_page_num = int(last_page.get_attribute("data-page"))
    last_page_url = last_page.get_attribute("href")
    q = urlparse(last_page_url).query
    extra_urls = [
        last_page_url.replace(q, f"page={i}") for i in range(2, last_page_num + 1)
    ]
except:
    extra_urls = []
urls = [None] + extra_urls
urls

# %%
items = []
for url in tqdm(urls, desc="Extracting"):
    if url:
        driver.get(url)
        driver.sleep(10)

    books = driver.find_elements(".item-header")

    end = False
    for book in books:
        title = book.find_element(By.CSS_SELECTOR, ".title-content").text
        href = book.find_element(
            By.CSS_SELECTOR, 'a[data-key="bib-title"]'
        ).get_attribute("href")
        try:
            author = book.find_element(By.CSS_SELECTOR, ".cp-author-link").text
        except:
            author = None
        try:
            subtitle = book.find_element(By.CSS_SELECTOR, ".cp-subtitle").text
        except:
            subtitle = None
        date = book.find_element(By.CSS_SELECTOR, ".cp-short-formatted-date").text

        if early_exit and href in existing_urls:
            end = True
            break

        items.append((title, subtitle, href, author, date))

    if end:
        break
driver.close()

# %%
if items:
    df = pd.DataFrame(items)
    df.columns = ["title", "subtitle", "url", "author", "added date"]
else:
    df = pd.DataFrame()

if early_exit:
    try:
        existing = pd.read_csv(output / "data.csv")
    except:
        existing = pd.DataFrame()
    df = pd.concat([df, existing], ignore_index=True)

df

# %%
df.to_csv(output / "data.csv", index=False)

# %%
df["added date"] = pd.to_datetime(df["added date"], format="%b %d, %Y")
has_author = ~df["author"].isna()
df.loc[has_author, "author"] = df.loc[has_author, "author"].apply(
    lambda v: unidecode(" ".join(v.split(", ")[::-1]))
)

# %%
if cutoff_year:
    df = df[df["added date"].dt.year <= cutoff_year]


# %%
summary1 = df.groupby(df["added date"].dt.year).count()[["title"]].reset_index()
summary1.columns = ["added year", "# of books"]
summary1.to_csv(output / "summary-all-by-year.csv", index=False)
summary1

# %%
current_year = df["added date"].dt.year.max()
current = df[df["added date"].dt.year == current_year]
summary2 = current.groupby(df["added date"].dt.month).count()[["title"]].reset_index()
summary2.columns = ["added month", "# of books"]
max_month = summary2["added month"].max()
missing_months = [
    i for i in range(1, max_month + 1) if i not in summary2["added month"].tolist()
]
summary2 = pd.concat(
    [
        summary2,
        pd.DataFrame(
            {"added month": missing_months, "# of books": [0] * len(missing_months)}
        ),
    ],
).sort_values(["added month"])
summary2["added month"] = summary2["added month"].astype(int)
summary2["# of books"] = summary2["# of books"].astype(int)
summary2.to_csv(output / f"summary-{current_year}-by-month.csv", index=False)
summary2

# %%
summary3 = current.groupby(df["author"]).count()[["title"]].reset_index()
summary3.columns = ["author", "# of books"]
summary3 = summary3.sort_values("# of books", ascending=False).reset_index(drop=True)
summary3.to_csv(output / f"summary-{current_year}-by-author.csv", index=False)
summary3

# %%
sns.set_style("whitegrid", {"grid.linestyle": "-."})

year = summary1["added year"].iloc[-1]
fig = plt.figure(figsize=(12, 12), constrained_layout=True)
fig.suptitle(f"CPL Year End Review {year}", fontsize=18, y=1.05)
gs = fig.add_gridspec(nrows=2, ncols=2)
ax1 = fig.add_subplot(gs[0, 0])
ax2 = fig.add_subplot(gs[0, 1])
ax3 = fig.add_subplot(gs[1, :])

# ax1
pal = [sns.color_palette("Reds_r", summary1.shape[0])[-1]] * (summary1.shape[0] - 1) + [
    sns.color_palette("Reds_r", summary1.shape[0])[0]
]
ax = sns.barplot(
    data=summary1,
    x="added year",
    y="# of books",
    palette=pal,
    hue="added year",
    legend=False,
    ax=ax1,
)
max_books = summary1["# of books"].max()
for bar in ax.patches:
    if bar.get_height() == max_books:
        ax.annotate(
            f"{max_books}",
            (bar.get_x() + bar.get_width() / 2, bar.get_height()),
            xytext=(0, 3),
            textcoords="offset points",
            ha="center",
            va="bottom",
        )
ax.margins(y=0.15)
total = summary1["# of books"].iloc[-1]
ax.set_xlabel("Year")
ax.set_title(f"I read {total} new books in {year}", {"fontsize": 14})
ax.yaxis.set_major_locator(MaxNLocator(integer=True))

# ax2
num_palettes = summary2["# of books"].shape[0]
ax = sns.barplot(
    data=summary2,
    x="added month",
    y="# of books",
    palette=sns.color_palette("Reds_r", num_palettes),
    hue="# of books",
    hue_order=summary2["# of books"].sort_values(ascending=False).values,
    ax=ax2,
)
month = calendar.month_name[
    summary2[summary2["# of books"] == summary2["# of books"].max()][
        "added month"
    ].iloc[0]
]
ax.set_xlabel("Month")
ax.set_title(f"My busiest reading month was {month}", {"fontsize": 14})
ax.yaxis.set_major_locator(MaxNLocator(integer=True))
if move_legend_outside:
    sns.move_legend(ax, "upper left", bbox_to_anchor=(1, 1))

# ax3
num_authors = min(12, summary3["author"].nunique())
ax = sns.barplot(
    data=summary3.head(num_authors),
    x="author",
    y="# of books",
    palette=sns.color_palette("Reds_r", num_authors),
    hue_order=summary3["# of books"]
    .sort_values(ascending=False)
    .head(num_authors)
    .values,
    hue="# of books",
    ax=ax3,
)
top_author = summary3.head(1).iloc[0]
author = top_author["author"]
book_count = top_author["# of books"]
book_word = "book" if book_count == 1 else "books"
ax.set_title(
    f"I read {book_count} {book_word} by {author}, more than any other author",
    {"fontsize": 14},
)
ax.tick_params(axis="x", labelrotation=30, labelsize=9)
ax.set_xlabel(f"Top {num_authors} Authors")
ax.yaxis.set_major_locator(MaxNLocator(integer=True))
if move_legend_outside:
    sns.move_legend(ax, "upper left", bbox_to_anchor=(1, 1))
fig.savefig(output / f"year-end-review-{year}.png", bbox_inches="tight", dpi=300)

# %%
text = "\n".join(
    current[["title", "subtitle"]].fillna("").agg(" ".join, axis=1)
).replace("’", "'")
wordcloud = WordCloud(
    background_color="white",
    stopwords=STOPWORDS | {"book", "books", "graphic", "novel", "vol", "volume"},
    max_words=max_words,
    regexp=r"[^\W\d_]+(?:'[^\W\d_]+)*",
    min_word_length=2,
    collocations=True,
).generate(text)
fig = plt.figure()
plt.imshow(wordcloud, interpolation="bilinear")
plt.axis("off")
fig.savefig(output / f"title-wordcloud-{year}", bbox_inches="tight", dpi=300)

# %%
