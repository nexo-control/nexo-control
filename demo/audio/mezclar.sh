#!/bin/sh
# Mezcla de la demo: música «Infinity» de fondo (baja sola con la voz) + 6 frases de voz; luego −14 LUFS / −1 dBTP
MUSICA=${1:-0.1}
VOZ=${2:-voz}      # voz = ElevenLabs (voz1.mp3…), kvoz = Kokoro (kvoz1.wav…)
EXT=${3:-mp3}
SALIDA=final-$VOZ.wav
ffmpeg -v error -y -i infinity.mp3 -i $VOZ"1.$EXT" -i $VOZ"2.$EXT" -i $VOZ"3.$EXT" -i $VOZ"4.$EXT" -i $VOZ"5.$EXT" -i $VOZ"6.$EXT" -filter_complex "\
[0:a]atrim=0:43.4,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=1.5,afade=t=out:st=41.4:d=2,volume=$MUSICA,aformat=sample_rates=44100:channel_layouts=stereo[musica];\
[1:a]adelay=350|350[v1];[2:a]adelay=6200|6200[v2];[3:a]adelay=11200|11200[v3];[4:a]adelay=16400|16400[v4];[5:a]adelay=28600|28600[v5];[6:a]adelay=38800|38800[v6];\
[v1][v2][v3][v4][v5][v6]amix=inputs=6:normalize=0,apad=whole_dur=43.4,highpass=f=80,aformat=sample_rates=44100:channel_layouts=stereo,asplit=2[voz][llave];\
[musica][llave]sidechaincompress=threshold=0.02:ratio=6:attack=40:release=500:makeup=1[musica_baja];\
[musica_baja][voz]amix=inputs=2:normalize=0[mezcla]" -map "[mezcla]" -t 43.4 -c:a pcm_s16le mezcla.wav
M=$(ffmpeg -hide_banner -nostats -i mezcla.wav -af loudnorm=I=-14:TP=-1:LRA=11:print_format=json -f null - 2>&1 | sed -n '/{/,/}/p')
v() { echo "$M" | grep "\"$1\"" | sed 's/.*: "\(.*\)".*/\1/'; }
ffmpeg -v error -y -i mezcla.wav -af "loudnorm=I=-14:TP=-1:LRA=11:measured_I=$(v input_i):measured_TP=$(v input_tp):measured_LRA=$(v input_lra):measured_thresh=$(v input_thresh):offset=$(v target_offset):linear=true,aresample=44100" -c:a pcm_s16le "$SALIDA"
