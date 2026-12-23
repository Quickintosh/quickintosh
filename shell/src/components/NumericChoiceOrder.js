.pragma library

// Return visual positions without ever changing the application's model indices.
function order(labels) {
    const indices=labels.map((_,index)=>index)
    const slots=[]
    const values=[]
    for(let i=0;i<labels.length;i++) {
        const text=String(labels[i]).trim()
        const match=text.match(/^([+-]?\d+(?:[.,]\d+)?)\s*(?:%|hz\b|fps\b|px\b|ms\b|s\b|min\b|h\b|bits?\b|°|[x×]|[—–-]|$)/i)
        if(!match)continue
        slots.push(i)
        values.push({index:i,numbers:(text.match(/[+-]?\d+(?:[.,]\d+)?/g)||[]).map(value=>Number(value.replace(',','.')))})
    }
    values.sort((a,b)=>{
        for(let i=0;i<Math.min(a.numbers.length,b.numbers.length);i++) {
            if(a.numbers[i]!==b.numbers[i])return b.numbers[i]-a.numbers[i]
        }
        return a.index-b.index
    })
    slots.forEach((slot,index)=>indices[slot]=values[index].index)
    return indices
}
