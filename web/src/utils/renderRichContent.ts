import DOMPurify from 'dompurify'
import MarkdownIt from 'markdown-it'

const markdown = new MarkdownIt({
  html: true,
  breaks: true,
  linkify: true,
  typographer: true,
})

const defaultLinkOpen = markdown.renderer.rules.link_open
markdown.renderer.rules.link_open = (tokens, index, options, env, self) => {
  tokens[index].attrSet('target', '_blank')
  tokens[index].attrSet('rel', 'noopener noreferrer nofollow')
  return defaultLinkOpen
    ? defaultLinkOpen(tokens, index, options, env, self)
    : self.renderToken(tokens, index, options)
}

export function renderRichContent(content: string): string {
  const rawHtml = markdown.render(content || '')
  const sanitized = DOMPurify.sanitize(rawHtml, {
    USE_PROFILES: { html: true },
    FORBID_TAGS: [
      'script', 'style', 'iframe', 'object', 'embed', 'form', 'input',
      'textarea', 'select', 'button', 'link', 'meta', 'base', 'svg', 'math',
    ],
    FORBID_ATTR: ['style', 'srcdoc'],
    ADD_ATTR: ['target', 'rel', 'class'],
  })

  // Raw HTML links do not pass through markdown-it's link renderer.
  const documentFragment = new DOMParser().parseFromString(sanitized, 'text/html')
  documentFragment.querySelectorAll('a').forEach((link) => {
    link.setAttribute('target', '_blank')
    link.setAttribute('rel', 'noopener noreferrer nofollow')
  })
  return documentFragment.body.innerHTML
}
