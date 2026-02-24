// Filter out reasoning section from agent responses
function formatMessage(text) {
  // Remove reasoning section if present
  const reasoningRegex = /Reasoning:\n([\s\S]*?)\n\n(?=[A-Z])/;
  text = text.replace(reasoningRegex, '');

  // Remove other common reasoning patterns
  text = text.replace(/<reasoning>[\s\S]*?<\/reasoning>/g, '');
  text = text.replace(/\[REASONING\][\s\S]*?\[\/REASONING\]/g, '');

  return text;
}

module.exports = { formatMessage };
