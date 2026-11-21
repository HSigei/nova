// This MUST be the first code that runs - imported first in main.tsx
const _includes = String.prototype.includes;
const _toLowerCase = String.prototype.toLowerCase;
const _toUpperCase = String.prototype.toUpperCase;
// @ts-ignore
String.prototype.includes = function(search, ...args) {
  if (this == null) return false;
  return _includes.call(String(this), search ?? "", ...args);
};
// @ts-ignore
String.prototype.toLowerCase = function(...args) {
  if (this == null) return "";
  return _toLowerCase.call(String(this), ...args);
};
// @ts-ignore
String.prototype.toUpperCase = function(...args) {
  if (this == null) return "";
  return _toUpperCase.call(String(this), ...args);
};