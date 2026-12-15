# G.R.E.A.T.: GREAT_PORT und GREAT_HOST fuer Start.sh bestimmen.
# Einbinden mit ". tools/great-env.sh" im Projektordner.
# Vorrang: gesetzte Umgebungsvariable, dann Zeile in .env, sonst Standard (8000 / 127.0.0.1).

great_env_value() {
    # letzte Zeile "NAME=Wert" aus .env, ohne Zeilenende-CR und ohne umschliessende Anfuehrungszeichen
    grep -E "^$1=" .env | tail -n 1 | cut -d= -f2- | tr -d '\r' \
        | sed -e 's/^"\(.*\)"$/\1/' -e "s/^'\(.*\)'\$/\1/"
}

if [ -f .env ]; then
    if [ -z "${GREAT_PORT:-}" ]; then GREAT_PORT=$(great_env_value GREAT_PORT); fi
    if [ -z "${GREAT_HOST:-}" ]; then GREAT_HOST=$(great_env_value GREAT_HOST); fi
fi
GREAT_PORT=${GREAT_PORT:-8000}
GREAT_HOST=${GREAT_HOST:-127.0.0.1}
export GREAT_PORT GREAT_HOST
