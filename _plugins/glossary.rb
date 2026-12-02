# frozen_string_literal: true

require "cgi"

# Glossary pop-ups
#
# _data/glossary.yml lists the terms that recur in the articles. After a post or
# case page is rendered, this marks the FIRST use of each term in running text
# and nothing else:
#
#   <button type="button" class="term" popovertarget="g-cdc-1">CDC</button>
#   <span class="gloss" popover id="g-cdc-1">…definition…</span>
#
# The native Popover API opens and closes the definition, so there is no
# script. A "Terms in this piece" disclosure at the end of the prose lists the
# same definitions, which is the whole feature in a browser without popovers.
#
# The page is edited as text, so every byte outside a marked term stays as it
# was. Only text inside a classless paragraph or list item counts: headings,
# links, code, tables, figures, buttons, disclosures and any classed wrapper
# (summary, section list, case scan, footnotes) are left alone. A page opts out
# with `glossary: false` in its front matter.
module Glossary
  PROSE_OPEN = /<div\b[^>]*\bclass="(?:[^"]*\s)?prose(?:\s[^"]*)?"[^>]*>/.freeze
  TOKEN = %r{
    <!--.*?-->
    | <script\b.*?</script\s*> | <style\b.*?</style\s*>
    | </?[a-zA-Z][^\s>/]*(?:"[^"]*"|'[^']*'|[^>"'])*>
    | [^<]+ | <
  }mx.freeze
  VOID = %w[area base br col embed hr img input link meta source track wbr].freeze
  # Text inside any of these is never marked.
  SKIP = %w[h1 h2 h3 h4 h5 h6 a code pre kbd samp var table figure figcaption button
            details summary script style nav aside svg math textarea select label
            form template iframe noscript].freeze
  # A block wrapper with a class is a layout component, not running prose.
  BLOCKS = %w[div section article aside ul ol p li blockquote dl dd dt header footer main].freeze
  COLLECTIONS = %w[posts work].freeze

  Entry = Struct.new(:id, :term, :short, :more)

  module_function

  def applies?(doc)
    flag = doc.data["glossary"]
    return flag if flag == true || flag == false

    doc.is_a?(Jekyll::Document) && COLLECTIONS.include?(doc.collection.label)
  end

  # Entries, one regexp over every form, and a form → entry lookup. Rebuilt only
  # when the data file is reloaded (the loaded array is a new object each time).
  def index(site)
    list = site.data["glossary"]
    return nil unless list.is_a?(Array) && !list.empty?
    return @index if @index && @index[:source].equal?(list)

    lookup = {}
    pieces = []
    list.each do |row|
      entry = Entry.new(row["id"], row["term"], row["short"], row["more"])
      ([row["term"]] + Array(row["aliases"])).each do |form|
        key = norm(form)
        lookup[key] = entry
        words = form.split(/\s+/).map { |w| Regexp.escape(w) }.join('\s+')
        pieces << [form.length, form.match?(/[A-Z]/) ? words : "(?i:#{words}s?)"]
      end
    end
    body = pieces.sort_by { |len, _| -len }.map(&:last).join("|")
    pattern = Regexp.new("(?<![\\w-])(?:#{body})(?![\\w-])")
    titles = {}
    site.documents.each { |d| titles[d.url] = d.data["title"] }
    warn_links(list, titles)
    @index = { source: list, lookup: lookup, pattern: pattern, titles: titles }
  end

  def warn_links(list, titles)
    list.each do |row|
      next if row["more"].nil? || titles.key?(row["more"])

      Jekyll.logger.warn "Glossary:", "#{row['id']}: `more` #{row['more']} is not a page on this site"
    end
  end

  def norm(text)
    text.downcase.gsub(/\s+/, " ")
  end

  def entry_for(idx, matched)
    key = norm(matched)
    idx[:lookup][key] || idx[:lookup][key.chomp("s")]
  end

  def eligible?(stack)
    return false unless stack.any? { |t| %w[p li].include?(t[:name]) }

    stack.none? { |t| t[:skip] || (t[:classed] && BLOCKS.include?(t[:name])) }
  end

  def esc(text)
    CGI.escapeHTML(text.to_s)
  end

  def link_for(entry, idx, page_url)
    return "" if entry.more.nil? || entry.more == page_url

    label = idx[:titles][entry.more]
    label = label ? "Related: #{label}" : "Read more"
    %( <a href="#{esc(entry.more)}">#{esc(label)}</a>)
  end

  # Marks the first use of each term in one text run.
  def mark(text, idx, used, found, page_url)
    out = +""
    pos = 0
    text.scan(idx[:pattern]) do
      m = Regexp.last_match
      entry = entry_for(idx, m[0])
      next if entry.nil? || used[entry.id]

      used[entry.id] = true
      found << entry
      uid = "g-#{entry.id}-1"
      out << text[pos...m.begin(0)]
      out << %(<button type="button" class="term" popovertarget="#{uid}">#{m[0]}</button>)
      out << %(<span class="gloss" popover id="#{uid}">#{esc(entry.short)}#{link_for(entry, idx, page_url)}</span>)
      pos = m.end(0)
    end
    out << text[pos..]
  end

  # Walks the prose region token by token, marking text where it is eligible.
  def walk(region, idx, page_url)
    stack = []
    used = {}
    found = []
    out = region.gsub(TOKEN) do |tok|
      if tok.start_with?("<!--", "<script", "<style")
        tok
      elsif tok == "<" || !tok.start_with?("<")
        eligible?(stack) ? mark(tok, idx, used, found, page_url) : tok
      elsif tok.start_with?("</")
        name = tok[2..][/\A[a-zA-Z][^\s>]*/].to_s.downcase
        if (i = stack.rindex { |t| t[:name] == name })
          stack.slice!(i..)
        end
        tok
      else
        name = tok[1..][/\A[a-zA-Z][^\s>\/]*/].to_s.downcase
        unless VOID.include?(name) || tok.end_with?("/>")
          stack << {
            name: name,
            classed: tok.match?(/\sclass\s*=/i),
            skip: SKIP.include?(name) || tok.match?(/\saria-hidden\s*=\s*["']?true|\shidden[\s>=\/]/i)
          }
        end
        tok
      end
    end
    [out, found]
  end

  # Index of the </div> that closes the div opened just before `from`.
  def region_end(html, from)
    depth = 1
    html.scan(%r{<div\b|</div\s*>}i) do
      m = Regexp.last_match
      next if m.begin(0) < from

      depth += m[0].start_with?("</") ? -1 : 1
      return m.begin(0) if depth.zero?
    end
    nil
  end

  def terms_list(found, idx, page_url)
    rows = found.map do |e|
      "<dt>#{esc(e.term)}</dt><dd>#{esc(e.short)}#{link_for(e, idx, page_url)}</dd>"
    end
    %(<details id="terms-in-this-piece"><summary>Terms in this piece</summary><dl>#{rows.join}</dl></details>)
  end

  def process(html, site, page_url)
    idx = index(site)
    return html unless idx

    open = html.match(PROSE_OPEN)
    return html unless open

    start = open.end(0)
    stop = region_end(html, start)
    return html unless stop

    region, found = walk(html[start...stop], idx, page_url)
    return html if found.empty?

    "#{html[0...start]}#{region}#{terms_list(found, idx, page_url)}#{html[stop..]}"
  end
end

Jekyll::Hooks.register %i[pages documents], :post_render do |doc|
  next unless doc.output_ext == ".html" && doc.output.is_a?(String)
  next unless Glossary.applies?(doc)

  doc.output = Glossary.process(doc.output, doc.site, doc.url)
end
