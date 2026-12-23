// The functions of a .js library of the shell, for Node.
import {readFileSync} from 'node:fs'
import vm from 'node:vm'

export function library(path) {
    const text = readFileSync(new URL(`../shell/src/${path}`, import.meta.url), 'utf8').replace(/^\.pragma.*/, '')
    const names = [...text.matchAll(/^(?:function|const) (\w+)/gm)].map(found => found[1])
    return vm.runInNewContext(`(() => {${text}\nreturn {${names}}})()`)
}
