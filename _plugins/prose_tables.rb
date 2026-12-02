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
# A table that opts in with `{: .bars}` on the line after it also gets magnitude
# bars: each figure cell gets `--pct`, its value as a share of the column's
# largest, which explain.css draws as a thin bar under the figure. The bar is
# decoration; the figure stays the accessible value. The table is marked
# `data-explain="bars"`, which is what makes _plugins/explain.rb load that CSS.
#
# Which columns get bars: name them with `data-bars`, matched against the header
# text (case and spacing ignored):
#
#     {: .bars data-bars="Finished,Cancelled"}
#
# Only those columns are drawn. A count or an identifier (Runs, Accounts, Year)
# measures nothing the reader should compare, so name the columns that do. With
# `{: .bars}` alone every figure column gets a bar, which suits a table whose
# columns are all comparable (the latency percentiles).
#
# Each column is scaled to its own largest figure. When the story runs across
# the named columns (a before and an after of one metric, validation against
# what followed), put them on one scale:
#
#     {: .bars data-bars="Schema only,With the semantic layer" data-bars-scale="shared"}
#
# Only tables inside .prose are touched, and the ledger is left alone. The page
# is edited as text, table by table, so nothing outside a table is re-serialised.
module ProseTables
  NUMBER = %r{\A[~≈<>≤≥±+\-−–$€£]*\s*\d[\d,.\s]*(?:[–-]\s*\d[\d,.]*)?\s*(?:%|×|x|ms|µs|s|sec|min|h|kb|mb|gb|tb|k|m|b|pp)?\z}i.freeze
  NEUTRAL = %r{\A(?:|—|–|-|n/a|none)\z}i.freeze
  TABLE   = %r{<table\b.*?</table>}m.freeze
  # Bar tables. A ratio such as "3 of 35" counts as a figure there. A single
  # figure parses to one number (time units to milliseconds, k/m/b and byte units
  # to their multiples); a range, a negative or anything else gets no bar.
  RATIO   = /\A(\d[\d,]*(?:\.\d+)?)\s+of\s+(\d[\d,]*(?:\.\d+)?)\z/i.freeze
  FIGURE  = /\A[~≈<>≤≥+$€£]*\s*(\d[\d,]*(?:\.\d+)?)\s*(%|×|x|µs|ms|sec|s|min|h|kb|mb|gb|tb|k|m|b)?\z/i.freeze
  SCALE   = { "µs" => 0.001, "ms" => 1, "s" => 1000, "sec" => 1000, "min" => 60_000, "h" => 3_600_000,
              "k" => 1e3, "m" => 1e6, "b" => 1e9, "kb" => 1e3, "mb" => 1e6, "gb" => 1e9, "tb" => 1e12 }.freeze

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

  def magnitude(text)
    if (m = text.strip.match(RATIO))
      den = m[2].delete(",").to_f
      return den.positive? ? m[1].delete(",").to_f / den : nil
    end
    return nil unless (m = text.strip.match(FIGURE))

    m[1].delete(",").to_f * (SCALE[m[3].to_s.downcase] || 1)
  end

  # Sets --pct on every parsed figure cell: its value over the column maximum, or
  # over the largest value in any barred column when the table says
  # `data-bars-scale="shared"`.
  def add_bars(table, rows, labels)
    added = false
    named = table["data-bars"]&.split(",")&.map { |n| n.downcase.gsub(/\s+/, " ").strip }&.reject(&:empty?)
    columns = (1...rows.map(&:size).max.to_i).filter_map do |i|
      next if named && !named.include?(labels[i].to_s.downcase)

      cells = rows.map { |r| r[i] }.compact.select { |c| c.name == "td" && c["class"].to_s.split.include?("num") }
      cells.map { |c| [c, magnitude(squish(c))] }.reject { |_, v| v.nil? }
    end
    shared = table["data-bars-scale"] == "shared" ? columns.flatten(1).map(&:last).max : nil
    columns.each do |values|
      top = shared || values.map(&:last).max
      next unless top&.positive?

      values.each do |c, v|
        pct = v.positive? ? [(v / top * 100).round, 1].max : 0
        c["style"] = [c["style"].to_s.strip.chomp(";"), "--pct: #{pct}%"].reject(&:empty?).join("; ")
        added = true
      end
    end
    table["data-explain"] = "bars" if added
  end

  def decorate(table)
    # A blank corner cell (`| |` or `&nbsp;` over a row-label column) heads
    # nothing, so it is a td, not an empty th that assistive technology announces.
    table.css("thead th").each { |th| th.name = "td" if squish(th).empty? }
    table["role"] = "table"
    table.css("thead, tbody, tfoot").each { |n| n["role"] = "rowgroup" }
    table.css("tr").each { |n| n["role"] = "row" }
    table.css("thead th").each { |n| n["role"] = "columnheader" }
    table.css("tbody th").each { |n| n["role"] = "rowheader" }
    table.css("td").each { |n| n["role"] = "cell" }

    head = table.at_css("thead tr") || table.at_css("tr")
    labels = head ? head.css("th, td").map { |c| squish(c) } : []
    rows = table.css("tbody tr").map { |r| r.css("th, td").to_a }
    bars = table["class"].to_s.split.include?("bars")
    rows.each do |cells|
      cells.each_with_index do |c, i|
        next unless c.name == "td"

        c["data-label"] = labels[i] if labels[i] && !labels[i].empty?
        # A figure cell gets tabular numerals; a text cell must not, because
        # Inter's tnum also widens the hyphen.
        figure = squish(c).match?(NUMBER) || (bars && squish(c).match?(RATIO))
        c["class"] = (c["class"].to_s.split << "num").uniq.join(" ") if i.positive? && figure
      end
    end

    add_bars(table, rows, labels) if bars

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
