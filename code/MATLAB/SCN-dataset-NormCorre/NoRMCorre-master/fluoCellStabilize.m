function fluoCellStabilize(inputPath, outputPath)

file_type = 'tif';

files = dir(strcat(inputPath,'\*.',file_type));
video_length = length(files);

Y = ReadImgList(inputPath, file_type, video_length);

Y = single(Y); % convert to single precision 
Y = Y - min(Y(:));

%% set parameters (first try out rigid motion correction)
options_rigid = NoRMCorreSetParms('d1',size(Y,1),'d2',size(Y,2),'bin_width',200,'max_shift',15,'us_fac',50,'init_batch',200);

%% perform motion correction
tic; [M1,~,~,~] = normcorre(Y,options_rigid); toc

%     %% now try non-rigid motion correction (also in parallel)
%     options_nonrigid = NoRMCorreSetParms('d1',size(Y,1),'d2',size(Y,2),'grid_size',[32,32],'mot_uf',4,'bin_width',200,'max_shift',15,'max_dev',3,'us_fac',50,'init_batch',200);
%     tic; [M2,shifts2,template2,options_nonrigid] = normcorre_batch(Y,options_nonrigid); toc


write_video(double(M1), outputPath, file_type, 1);
%     write_video(double(M2), output_folder_Stabilized_NoRigid, file_type, 1);