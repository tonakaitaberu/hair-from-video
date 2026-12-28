import * as T from 'three'

import {GTAOPass} from 'three/addons/postprocessing/GTAOPass.js'

import {FullScreenQuad} from 'three/addons/postprocessing/Pass.js'
import {lighting} from './illumination.js'
export const {installPCSS,aoRenderer}=lighting(T,GTAOPass,FullScreenQuad)
