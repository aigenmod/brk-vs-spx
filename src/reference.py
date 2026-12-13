"""Published calendar-year returns used to validate the downloaded data (percent).

Source: the table on the first page of Berkshire Hathaway's annual shareholder letter
("Berkshire's Performance vs. the S&P 500"): Berkshire per-share market value change
and S&P 500 with dividends included. Values were transcribed by hand; spot-check them
against https://www.berkshirehathaway.com/letters/ before relying on them.
"""

# year: (Berkshire market value change, S&P 500 total return)
ANNUAL = {
    1990: (-23.1, -3.1),
    1991: (35.6, 30.5),
    1992: (29.8, 7.6),
    1993: (38.9, 10.1),
    1994: (25.0, 1.3),
    1995: (57.4, 37.6),
    1996: (6.2, 23.0),
    1997: (34.9, 33.4),
    1998: (52.2, 28.6),
    1999: (-19.9, 21.0),
    2000: (26.6, -9.1),
    2001: (6.5, -11.9),
    2002: (-3.8, -22.1),
    2003: (15.8, 28.7),
    2004: (4.3, 10.9),
    2005: (0.8, 4.9),
    2006: (24.1, 15.8),
    2007: (28.7, 5.5),
    2008: (-31.8, -37.0),
    2009: (2.7, 26.5),
    2010: (21.4, 15.1),
    2011: (-4.7, 2.1),
    2012: (16.8, 16.0),
    2013: (32.7, 32.4),
    2014: (27.0, 13.7),
    2015: (-12.5, 1.4),
    2016: (23.4, 12.0),
    2017: (21.9, 21.8),
    2018: (2.8, -4.4),
    2019: (11.0, 31.5),
    2020: (2.4, 18.4),
    2021: (29.6, 28.7),
    2022: (4.0, -18.1),
    2023: (15.8, 26.3),
    2024: (25.5, 25.0),
}
