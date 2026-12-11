-- PLOS ONE Pandoc Lua filter for Word (.docx) manuscript assembly.
-- 1. Promotes the single H1 manuscript title to Word "Title" paragraph style
--    and shifts H2/H3/H4 to Heading 1/2/3 (strictly <= 3 heading levels per PLOS ONE).
-- 2. Renders inline Markdown code spans (e.g., `SDR`, `preflight`) as regular
--    body text so metric names and method labels match PLOS ONE typography.
-- 3. Normalizes leading "**Figure N.**" captions to PLOS ONE "**Fig N.**" format.

function Header(el)
  if el.level == 1 then
    return pandoc.Div(
      { pandoc.Para(el.content) },
      pandoc.Attr("", {}, { ["custom-style"] = "Title" })
    )
  else
    el.level = el.level - 1
    if FORMAT == "docx" and pandoc.utils.stringify(el.content) == "Abstract" then
      -- PLOS asks for the title page and author information on a separate page.
      return { pandoc.RawBlock("openxml",
        '<w:p><w:r><w:br w:type="page"/></w:r></w:p>'), el }
    end
    return el
  end
end

function Code(el)
  return pandoc.Str(el.text)
end

-- PLOS requests ordinary text for isolated variables and symbols. Keep full
-- equations as editable Word equations.
function Math(el)
  if el.mathtype == "InlineMath" and el.text:match("^%a$") then
    return pandoc.Emph({ pandoc.Str(el.text) })
  end
end

function Para(el)
  if #el.content >= 1 and el.content[1].t == "Strong" then
    local strong_inlines = el.content[1].content
    if #strong_inlines >= 1 and strong_inlines[1].t == "Str" and strong_inlines[1].text == "Figure" then
      strong_inlines[1].text = "Fig"
    end
  end
  return el
end
