source "https://rubygems.org"

gem "jekyll", "~> 4.3"
gem "webrick", "~> 1.8"
# _plugins/prose_tables.rb parses the rendered HTML. Declared here, not left to
# arrive through html-proofer in the :test group, so a build never loses it.
gem "nokogiri", "~> 1.19"

group :jekyll_plugins do
  gem "jekyll-sitemap"
  gem "jekyll-feed"
  gem "jekyll-redirect-from"
end

group :test do
  gem "html-proofer", "~> 5.0"
  gem "rake", "~> 13.0"
end

gem "tzinfo-data", platforms: [:windows, :jruby]
gem "wdm", "~> 0.1.0", platforms: [:windows]
