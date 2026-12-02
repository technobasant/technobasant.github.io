# frozen_string_literal: true

# Explainer assets, loaded only where they are used
#
# The explainer components (_includes/stepper.html, explorer.html, funnel.html,
# topology.html, evidence.html and the bar tables from prose_tables.rb) each
# carry a `data-explain="<kind>"` attribute. After a page is rendered this looks
# for that marker and, when it is there, adds the stylesheet to the head and, for
# the components that need script (the stepper, the explorer and the topology),
# a deferred script before the end of the body. A page without a component gets
# nothing, so authors set no front-matter flag and every other page pays nothing.
#
# The page is edited as text, like prose_tables.rb and glossary.rb, and for the
# same reason: two string insertions leave every other byte as the layout wrote
# it, where parsing and re-serialising the whole page would not.
#
# The stylesheet link follows the main one in _layouts/default.html (a plain
# link, no version query, no preload). The script follows site.js (a `defer`
# script with the site build time as its version).
#
# Runs after the other post_render hooks (low priority) because
# prose_tables.rb adds the marker to bar tables.
module Explain
  MARKER = /<[a-z][^>]*\sdata-explain="([a-z]+)"/i.freeze
  NEEDS_SCRIPT = %w[stepper explorer topology].freeze

  module_function

  def kinds(html)
    html.scan(MARKER).flatten.uniq
  end

  def process(html, site)
    found = kinds(html)
    return html if found.empty?

    base = site.config["baseurl"].to_s
    html = html.sub("</head>") { %(  <link rel="stylesheet" href="#{base}/assets/css/explain.css">\n</head>) }
    return html if (found & NEEDS_SCRIPT).empty?

    script = %(  <script src="#{base}/assets/js/explain.js?v=#{site.time.to_i}" defer></script>\n</body>)
    html.sub("</body>") { script }
  end
end

Jekyll::Hooks.register %i[pages documents], :post_render, priority: :low do |doc|
  next unless doc.output_ext == ".html" && doc.output.is_a?(String)

  doc.output = Explain.process(doc.output, doc.site)
end
