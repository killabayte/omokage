FAMILY ?= ..
# Omokage needs the cryptography package. The Quick start puts it in .venv.
PYTHON ?= $(if $(wildcard .venv/bin/python),.venv/bin/python,python3)

.PHONY: install uninstall test test-family test-callers publish-site
install:
	@python3 install.py

uninstall:
	@python3 install.py --uninstall

# Offline suite with synthetic data only.
test:
	@$(PYTHON) -m unittest discover -s tests -v

# Run Kurama's suite, with its memory test, against this checkout as Omokage.
test-callers:
	@set -eu; family=$$(mktemp -d); trap 'rm -rf "$$family"' EXIT; \
	for name in shinobi shogun niten kagami kurama; do ln -s "$(abspath $(FAMILY))/$$name" "$$family/$$name"; done; \
	ln -s "$(CURDIR)" "$$family/omokage"; \
	(cd "$$family/kurama" && TEST_FAMILY="$$family" python3 -m unittest discover -s tests -v)

test-family: test test-callers

# Publish just the committed static files; concurrent updates fail a normal fast-forward push.
publish-site:
	@set -eu; \
	tree=$$(git rev-parse HEAD:site); \
	if git fetch --quiet origin refs/heads/gh-pages 2>/dev/null; then \
	  parent=$$(git rev-parse FETCH_HEAD); \
	  if test "$$tree" = "$$(git rev-parse "$$parent^{tree}")"; then echo "Site is already published."; exit 0; fi; \
	  commit=$$(git commit-tree "$$tree" -p "$$parent" -m "Publish field guide from $$(git rev-parse --short HEAD)"); \
	else \
	  commit=$$(git commit-tree "$$tree" -m "Publish field guide from $$(git rev-parse --short HEAD)"); \
	fi; \
	git push origin "$$commit:refs/heads/gh-pages"
