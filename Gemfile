source "https://rubygems.org"

# Same engine and default plugins that GitHub Pages uses to build the site.
gem "github-pages", group: :jekyll_plugins
gem "webrick"

# Gems removed from Ruby 3.4's default set, needed by the github-pages stack locally.
gem "csv"
gem "base64"
gem "bigdecimal"
gem "logger"

# Link checking for the migration checks (_verify/run_all.sh); not used by GitHub Pages.
group :test do
  gem "html-proofer", "~> 5.0"
end
