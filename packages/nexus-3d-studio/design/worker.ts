import {precacheAndRoute,cleanupOutdatedCaches} from 'workbox-precaching'
declare const FILES:{url:string,revision:string}[]
cleanupOutdatedCaches()
precacheAndRoute(FILES,{ignoreURLParametersMatching:[]})
