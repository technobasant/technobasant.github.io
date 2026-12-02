# frozen_string_literal: true

require "nokogiri"

# Prose tables
#
# Markdown tables arrive as bare <table> elements with no hooks for CSS. After
# a page is rendered this adds the three things the stylesheet and assistive
# technology need, and nothing else:
#
#   data-label   on every body cell, copied from its column header, so a table
#                that restacks into cards on a phone can still name each value
#   table--numeric | table--text
#                numeric when most columns after the first hold figures, text
#                otherwise. Numeric tables keep their grid and scroll when they
#                must; text tables with three or more columns restack.
#   num          on body cells after the first that hold a figure, so only
#                figures get tabular numerals
#   ARIA roles   the stylesheet changes `display` on these elements, and a
#                browser that drops table semantics for display: block would
#                otherwise read the cards out as a run of paragraphs.
#
# Only tables inside .prose are touched, and the ledger is left alone. The page
# is edited as text, table by table, so nothing outside a table is re-serialised.
module ProseTables
  NUMBER = %r{\A[~≈<>≤≥±+\-−–$€£]*\s*\d[\d,.\s]*(?:[–-]\s*\d[\d,.]*)?\s*(?:%|×|x|ms|µs|s|sec|min|h|kb|mb|gb|tb|k|m|b|pp)?\z}i.freeze
  NEUTRAL = %r{\A(?:|—|–|-|n/a|none)\z}i.freeze
  TABLE   = %r{<table\b.*?</table>}m.freeze

  module_function

  def squish(node)
    node.text.tr("  ", "  ").gsub(/\s+/, " ").strip
  end

  def eligible?(table)
    table.ancestors.any? { |a| a.element? && a["class"].to_s.split.include?("prose") } &&
      table.ancestors.none? { |a| a.element? && a["class"].to_s.split.include?("ledger") }
  end

  def numeric_columns(rows, width)
    (1...width).count do |i|
      cells = rows.map { |r| r[i] }.compact.map { |c| squish(c) }.reject { |t| t.match?(NEUTRAL) }
      cells.any? && cells.count { |t| t.match?(NUMBER) } >= (cells.size * 0.75).ceil
    end
  end

  def decorate(table)
    table["role"] = "table"
    table.css("thead, tbody, tfoot").each { |n| n["role"] = "rowgroup" }
    table.css("tr").each { |n| n["role"] = "row" }
    table.css("thead th").each { |n| n["role"] = "columnheader" }
    table.css("tbody th").each { |n| n["role"] = "rowheader" }
    table.css("td").each { |n| n["role"] = "cell" }

    head = table.at_css("thead tr") || table.at_css("tr")
    labels = head ? head.css("th, td").map { |c| squish(c) } : []
    rows = table.css("tbody tr").map { |r| r.css("th, td").to_a }
    rows.each do |cells|
      cells.each_with_index do |c, i|
        next unless c.name == "td"

        c["data-label"] = labels[i] if labels[i] && !labels[i].empty?
        # A figure cell gets tabular numerals; a text cell must not, because
        # Inter's tnum also widens the hyphen.
        c["class"] = (c["class"].to_s.split << "num").uniq.join(" ") if i.positive? && squish(c).match?(NUMBER)
      end
    end

    width = labels.size
    kind = width > 1 && numeric_columns(rows, width) * 2 >= width - 1 && numeric_columns(rows, width).positive? ? "numeric" : "text"
    classes = table["class"].to_s.split << "table--#{kind}"
    table["class"] = classes.uniq.join(" ")
  end

  def process(html)
    return html unless html.include?("<table")

    page = Nokogiri::HTML5(html)
    flags = page.css("table").map { |t| eligible?(t) }
    found = html.scan(TABLE).size
    # Both parsers must see the same tables in the same order, or we do nothing.
    return html unless flags.size == found && flags.any?

    i = -1
    html.gsub(TABLE) do |markup|
      i += 1
      next markup unless flags[i]

      fragment = Nokogiri::HTML5.fragment(markup)
      table = fragment.at_css("table")
      next markup unless table

      decorate(table)
      fragment.to_html
    end
  end
end

Jekyll::Hooks.register %i[pages documents], :post_render do |doc|
  next unless doc.output_ext == ".html" && doc.output.is_a?(String)

  doc.output = ProseTables.process(doc.output)
end
