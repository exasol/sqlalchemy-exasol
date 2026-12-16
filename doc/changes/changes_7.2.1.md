# 7.2.1 - 2026-12-16

## Summary

This release switches to [Trusted Publishing](https://docs.pypi.org/trusted-publishers/).

The minimum supported Python version is now 3.11.5, as later `soupsieve` versions, needed to resolve a reported vulnerability, no longer support older versions.

## Security Issues

This release fixes vulnerabilities by updating dependencies:

| Dependency | Vulnerability | Affected | Fixed in |
|------------|---------------|----------|----------|
| black | CVE-2026-114134 | 26.5.1 | 26.10.1 |
| certifi | PYSEC-2026-4320 | 2026.7.22 | 2026.10.18 |
| filelock | CVE-2026-112907 | 3.32.7 | 4.2.1 |
| filelock | CVE-2026-112908 | 3.32.7 | 4.2.1 |
| filelock | CVE-2026-112909 | 3.32.7 | 4.2.1 |
| filelock | CVE-2026-112910 | 3.32.7 | 4.2.1 |
| filelock | CVE-2026-112911 | 3.32.7 | 4.2.1 |
| filelock | CVE-2026-112912 | 3.32.7 | 4.2.1 |
| filelock | CVE-2026-112913 | 3.32.7 | 4.2.1 |
| filelock | CVE-2026-112915 | 3.32.7 | 4.2.1 |
| filelock | CVE-2026-112935 | 3.32.7 | 4.2.1 |
| filelock | CVE-2026-112936 | 3.32.7 | 4.0.9 |
| filelock | CVE-2026-112938 | 3.32.7 | 4.2.1 |
| filelock | CVE-2026-112939 | 3.32.7 | 4.2.1 |
| filelock | CVE-2026-112940 | 3.32.7 | 4.2.1 |
| filelock | CVE-2026-144333 | 3.32.7 | 4.3.0 |
| filelock | CVE-2026-144334 | 3.32.7 | 4.3.0 |
| filelock | CVE-2026-144335 | 3.32.7 | 4.3.0 |
| filelock | CVE-2026-144336 | 3.32.7 | 4.3.0 |
| filelock | CVE-2026-144338 | 3.32.7 | 4.3.0 |
| filelock | CVE-2026-144339 | 3.32.7 | 4.3.0 |
| filelock | CVE-2026-144340 | 3.32.7 | 4.3.0 |
| filelock | CVE-2026-144342 | 3.32.7 | 4.3.0 |
| filelock | CVE-2026-144352 | 3.32.7 | 4.3.0 |
| filelock | CVE-2026-144353 | 3.32.7 | 4.3.0 |
| filelock | CVE-2026-144381 | 3.32.7 | 4.3.0 |
| filelock | CVE-2026-144382 | 3.32.7 | 4.3.0 |
| filelock | CVE-2026-144383 | 3.32.7 | 4.3.0 |
| filelock | CVE-2026-144384 | 3.32.7 | 4.3.0 |
| filelock | CVE-2026-144385 | 3.32.7 | 4.3.0 |
| filelock | CVE-2026-144386 | 3.32.7 | 4.3.0 |
| filelock | CVE-2026-144387 | 3.32.7 | 4.3.0 |
| filelock | CVE-2026-144388 | 3.32.7 | 4.3.0 |
| filelock | CVE-2026-144389 | 3.32.7 | 4.3.0 |
| filelock | CVE-2026-144391 | 3.32.7 | 4.3.0 |
| filelock | CVE-2026-144392 | 3.32.7 | 4.3.0 |
| filelock | CVE-2026-144393 | 3.32.7 | 4.3.0 |
| filelock | CVE-2026-144394 | 3.32.7 | 4.3.0 |
| filelock | CVE-2026-144395 | 3.32.7 | 4.3.0 |
| filelock | CVE-2026-144403 | 3.32.7 | 4.3.0 |
| filelock | CVE-2026-144404 | 3.32.7 | 4.3.0 |
| filelock | CVE-2026-144405 | 3.32.7 | 4.2.12 |
| gitpython | CVE-2026-110855 | 3.1.62 | 3.2.0 |
| gitpython | CVE-2026-110856 | 3.1.62 | 3.2.0 |
| gitpython | CVE-2026-110857 | 3.1.62 | 3.2.0 |
| gitpython | CVE-2026-110858 | 3.1.62 | 3.2.0 |
| gitpython | CVE-2026-110859 | 3.1.62 | 3.2.0 |
| gitpython | CVE-2026-114145 | 3.1.62 | 3.2.1 |
| msgpack | CVE-2026-114613 | 1.2.2 | 1.2.3 |
| pylint | CVE-2026-114608 | 4.0.8 | 4.0.9 |
| soupsieve | CVE-2026-126190 | 2.9.2 | 4.0.0 |
| soupsieve | CVE-2026-126191 | 2.9.2 | 3.0.2 |
| soupsieve | CVE-2026-126192 | 2.9.2 | 2.10.0 |
| soupsieve | CVE-2026-126193 | 2.9.2 | 3.0.2 |
| tornado | CVE-2026-115927 | 6.5.10 | 6.6 |
| tornado | CVE-2026-116577 | 6.5.10 | 6.6 |
| tornado | CVE-2026-116578 | 6.5.10 | 6.6 |
| tornado | CVE-2026-126347 | 6.5.10 | 6.6.1 |
| virtualenv | PYSEC-2026-4372 | 21.9.0 | 21.14.10 |
| virtualenv | PYSEC-2026-4373 | 21.9.0 | 21.14.9 |
| virtualenv | PYSEC-2026-4374 | 21.9.0 | 21.14.9 |
| virtualenv | PYSEC-2026-4375 | 21.9.0 | 21.14.9 |
| virtualenv | PYSEC-2026-4376 | 21.9.0 | 21.14.9 |
| virtualenv | PYSEC-2026-4377 | 21.9.0 | 21.14.9 |
| virtualenv | PYSEC-2026-4378 | 21.9.0 | 21.14.9 |
| virtualenv | PYSEC-2026-4379 | 21.9.0 | 21.14.9 |
| virtualenv | PYSEC-2026-4380 | 21.9.0 | 21.14.9 |
| virtualenv | PYSEC-2026-4381 | 21.9.0 | 21.14.9 |
| virtualenv | PYSEC-2026-4382 | 21.9.0 | 21.14.9 |
| virtualenv | PYSEC-2026-4383 | 21.9.0 | 21.14.9 |
| virtualenv | PYSEC-2026-4384 | 21.9.0 | 21.14.7 |
| virtualenv | PYSEC-2026-4385 | 21.9.0 | 21.14.4 |
| virtualenv | PYSEC-2026-4386 | 21.9.0 | 21.14.2 |
| virtualenv | PYSEC-2026-4387 | 21.9.0 | 21.14.2 |

## Refactorings

* #842: Removed support for Python 3.10 and updated to exasol-toolbox version 12.0.0
* #853: Dropped support for Python versions < 3.11.5

## Refactorings

* #859: Switched to Trusted Publishing

## Dependency Updates

### `main`

* Updated dependency `packaging:26.3` to `26.4`
* Updated dependency `pyexasol:3.0.0` to `3.0.1`
* Updated dependency `sqlalchemy:2.0.54` to `2.1.10`

### `dev`

* Updated dependency `exasol-toolbox:11.0.0` to `14.0.1`
* Updated dependency `nox:2026.8.17` to `2026.10.20`
* Updated dependency `pydantic:2.13.5` to `2.14.4`
* Updated dependency `pydantic-settings:2.15.0` to `2.16.4`
* Updated dependency `pytest:9.1.1` to `9.2.0`
