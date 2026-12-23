.pragma library

function normalized(value) {
    var text=String(value || '').trim().toLowerCase();
    if(typeof text.normalize==='function')return text.normalize('NFD').replace(/[\u0300-\u036f]/g,'');
    return text.replace(/[áàâãä]/g,'a').replace(/[éèêë]/g,'e').replace(/[íìîï]/g,'i').replace(/[óòôõö]/g,'o').replace(/[úùûü]/g,'u').replace(/ç/g,'c');
}
var brazilStates={ac:'Acre',al:'Alagoas',ap:'Amapá',am:'Amazonas',ba:'Bahia',ce:'Ceará',df:'Distrito Federal',es:'Espírito Santo',go:'Goiás',ma:'Maranhão',mt:'Mato Grosso',ms:'Mato Grosso do Sul',mg:'Minas Gerais',pa:'Pará',pb:'Paraíba',pr:'Paraná',pe:'Pernambuco',pi:'Piauí',rj:'Rio de Janeiro',rn:'Rio Grande do Norte',rs:'Rio Grande do Sul',ro:'Rondônia',rr:'Roraima',sc:'Santa Catarina',sp:'São Paulo',se:'Sergipe',to:'Tocantins'};
var countryNames={brazil:'BR',brasil:'BR',portugal:'PT',france:'FR',franca:'FR',germany:'DE',alemanha:'DE',spain:'ES',espanha:'ES','united states':'US','estados unidos':'US','united kingdom':'GB','reino unido':'GB',argentina:'AR',canada:'CA'};
function parse(value) {
    var original=String(value || '').trim(),raw=original.split(',').map(function(x){return x.trim()});
    if(raw.length===2 && raw[0]!=='' && raw[1]!=='' && isFinite(Number(raw[0])) && isFinite(Number(raw[1]))) {
        var lat=Number(raw[0]),lon=Number(raw[1]);
        return Math.abs(lat)<=90 && Math.abs(lon)<=180 ? {coordinates:lat+','+lon,name:'',country:'',region:''}:{error:true};
    }
    var parts=raw.filter(function(x){return !!x}),country='',region='';
    if(!parts.length)return {error:true};
    for(var i=parts.length-1;i>=0;i--) {
        var known=countryNames[normalized(parts[i])];
        if(known){country=known;parts.splice(i,1);break;}
    }
    if(!country && parts.length>1 && /^[A-Za-z]{2}$/.test(parts[0])) {country=parts.shift().toUpperCase();}
    if(!country && parts.length>1 && /^[A-Za-z]{2}$/.test(parts[parts.length-1])) {
        var suffix=normalized(parts[parts.length-1]);
        if(brazilStates[suffix]){country='BR';region=brazilStates[suffix];parts.pop();}
        else country=parts.pop().toUpperCase();
    }
    if(country==='BR') {
        for(var j=parts.length-1;j>=0 && parts.length>1;j--) {
            var state=brazilStates[normalized(parts[j])];
            if(state){region=state;parts.splice(j,1);break;}
        }
    }
    if(parts.length>1 && !region)region=parts.length===2 ? parts[1]:'';
    return {name:parts[0] || '',country:country,region:region};
}
function pick(results,query) {
    var matching=(results || []).filter(function(item){return !query.country || normalized(item.country_code)===normalized(query.country)});
    var exact=matching.filter(function(item){return normalized(item.name)===normalized(query.name)});
    if(exact.length)matching=exact;
    if(query.region){var regional=matching.filter(function(item){return normalized(item.admin1)===normalized(query.region) || normalized(item.admin2)===normalized(query.region)});if(regional.length)matching=regional;else return null;}
    matching.sort(function(a,b){return Number(b.population || 0)-Number(a.population || 0)});
    return matching[0] || null;
}
