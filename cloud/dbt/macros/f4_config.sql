{# The DuckDB adapter resolves config/ from the same working directory as the lake. #}
{% macro f4_config(name) %}
    {% set rows = run_query("select content from read_text('config/" ~ name ~ ".yaml')") %}
    {{ return(fromyaml(rows.columns[0].values()[0])) }}
{% endmacro %}
