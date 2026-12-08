function video_alignment_nointerp_nonrigid(inputpath,outputpath,opt)

addpath('./NoRMCorre-master/');

%% inputpathAll and outputpathAll collection
inputpathAll = [];
outputpathAll = [];
outputpathOriginalAvgAll = [];
outputpathAvgAll = [];
outputpathMaxAll = [];
outputpathCorAll = [];
outputpathShiftsAll = [];
for item=1:size(inputpath,1)
    dirinputpath = dir([inputpath{item,1},'/','*',opt.video.filetype]);
    foldername = dirinputpath(1).folder;
    nameCell = Sortnat_Name(dirinputpath);
    inputpathtmp = repmat({''},[size(nameCell,1),1]);
    outputpathtmp = repmat({''},[size(nameCell,1),1]);
    outputpathAvg = outputpathtmp;
    outputpathMax = outputpathtmp;
    outputpathCor = outputpathtmp;
    outputpathShifts = outputpathtmp;
    outputpathOriginalAvg = outputpathtmp;
    Nindex = ceil(log10(size(nameCell,1)+1));
    Nindex = max(Nindex,4);
    for cont=1:size(nameCell,1)
        inputpathtmp{cont,1} = [foldername,'/',nameCell{cont,1}];
        outputpathtmp{cont,1} = [outputpath{item,1},'/',sprintf(['%0' num2str(Nindex) 'd'],cont),'.',opt.video.filetype];
        outputpathAvg{cont,1} = [outputpath{item,1}(1:end-length(opt.collection.processedvideo)-1),'/AvgAll'];
        if ~exist(outputpathAvg{cont,1}) mkdir(outputpathAvg{cont,1}); end
        outputpathAvg{cont,1} = [outputpathAvg{cont,1},'/',sprintf(['%0' num2str(Nindex) 'd'],cont),'.',opt.video.filetype];
        outputpathMax{cont,1} = [outputpath{item,1}(1:end-length(opt.collection.processedvideo)-1),'/MaxAll'];
        if ~exist(outputpathMax{cont,1}) mkdir(outputpathMax{cont,1}); end
        outputpathMax{cont,1} = [outputpathMax{cont,1},'/',sprintf(['%0' num2str(Nindex) 'd'],cont),'.',opt.video.filetype];
        outputpathCor{cont,1} = [outputpath{item,1}(1:end-length(opt.collection.processedvideo)-1),'/CorAll'];
        if ~exist(outputpathCor{cont,1}) mkdir(outputpathCor{cont,1}); end
        outputpathCor{cont,1} = [outputpathCor{cont,1},'/',sprintf(['%0' num2str(Nindex) 'd'],cont),'.',opt.video.filetype];
        outputpathShifts{cont,1} = [outputpath{item,1}(1:end-length(opt.collection.processedvideo)-1),'/Shifts'];
        if ~exist(outputpathShifts{cont,1}) mkdir(outputpathShifts{cont,1}); end
        outputpathShifts{cont,1} = [outputpathShifts{cont,1},'/',sprintf(['shifts','%0' num2str(Nindex) 'd'],cont),'.mat'];
        outputpathOriginalAvg{cont,1} = [outputpath{item,1}(1:end-length(opt.collection.processedvideo)-1),'/OriginalAvg'];
        if ~exist(outputpathOriginalAvg{cont,1}) mkdir(outputpathOriginalAvg{cont,1}); end
        outputpathOriginalAvg{cont,1} = [outputpathOriginalAvg{cont,1},'/',sprintf(['%0' num2str(Nindex) 'd'],cont),'.',opt.video.filetype];
    end
    inputpathAll{item,1} = inputpathtmp;
    outputpathAll{item,1} = outputpathtmp;
    outputpathAvgAll{item,1} = outputpathAvg;
    outputpathMaxAll{item,1} = outputpathMax;
    outputpathCorAll{item,1} = outputpathCor;
    outputpathShiftsAll{item,1} = outputpathShifts;
    outputpathOriginalAvgAll{item,1} =outputpathOriginalAvg;
end
clear outputpathAvg outputpathMax outputpathCor


%% change to load bigtif file
testnum = 1;
Info = [];
while isempty(Info)
    Info=imfinfo(inputpathAll{testnum,1}{1,1});
    testnum = testnum + 1;
end
Width=Info.Width;
Height=Info.Height;
d1 = Height(1);
d2 = Width(1);
type = opt.alignment.type;
bin_width = opt.alignment.bin_width;
max_shift = opt.alignment.max_shift;
us_fac = opt.alignment.us_fac;
init_batch = opt.alignment.init_batch;
grid_size1 = opt.alignment.grid_size1;
grid_size2 = opt.alignment.grid_size2;
mot_uf = opt.alignment.mot_uf;
max_dev = opt.alignment.max_dev;
iter = opt.alignment.iter;

if(strcmp(type,'nonrigid'))
    disp('option: motion correction');
    options_nonrigid = NoRMCorreSetParms('d1',d1,'d2',d2,'grid_size',[grid_size1,grid_size2],'mot_uf',mot_uf,'bin_width',bin_width,'max_shift',max_shift,'max_dev',max_dev,'us_fac',us_fac,'init_batch',init_batch,'iter',iter);
%     options_rigid = NoRMCorreSetParms('d1',d1,'d2',d2,'bin_width',bin_width,'max_shift',max_shift,'us_fac',us_fac,'init_batch',init_batch,'iter',iter);
%%%%%%%%%%%%%%%%%%% 多通道数据的处理 %%%%%%%%%%%%%%%%%%%
    Channels_template_flag = opt.Channels_template_flag;
    % 获取模板通道和其他非模板通道
    template_item = find(Channels_template_flag==1);
    template_item = template_item(:);
    other_item = find(Channels_template_flag==0);
    other_item = other_item(:);
    Template_Shifts1 = [];
    Template_Shifts2 = [];
    %% 模板通道数据处理
    for IND=1:size(template_item,1)
        item = template_item(IND);
        AvgAll = [];
        OriginalAvg = [];
        shiftsAll = [];
        % 模板通道处理
        for idx = 1:size(inputpathAll{item,1},1)
            tiffInfo = imfinfo(inputpathAll{item,1}{idx,1});
            options_nonrigid.tiffInfo = tiffInfo;
            options_nonrigid.inputpathAll = inputpathAll{item,1}{idx,1};
            options_nonrigid.OutputPath = inputpathAll{item,1}{idx,1};
            img = tifread(inputpathAll{item,1}{idx,1});
            img = double(img);
            if size(img,3)>1
                OriginalAvg(:,:,idx) = mean(img,3);
                [imgReg,shiftsReg,~,~] = normcorre_batch3(img,options_nonrigid);
%                 [~,shiftsReg,~,~] = normcorre_batch3(img,options_rigid);
%  %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%                         
%                 % According the shifts to correct motion
%                 fill_value = min(min(mean(img,3)));
%                 imgReg = zeros(size(img));
%                 for i=1:size(imgReg,3)
%                     T = [1,0,0;0,1,0;round(shiftsReg(i,1).shifts(:,:,1,2)),round(shiftsReg(i,1).shifts(:,:,1,1)),1];
%                     tform = affine2d(T);
%                     I = double(img(:,:,i));
%                     IReg = imwarp(I,tform,'OutputView',imref2d(size(I)),'FillValues',fill_value);
%                     imgReg(:,:,i) = IReg;
%                 end
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%                
                imgReg = double(imgReg);
                Avg = mean(imgReg,3);
            else
                OriginalAvg(:,:,idx) = img;
                imgReg = double(img);
                Avg = imgReg;
                shiftsReg = [];
            end
            AvgAll = cat(3,AvgAll,Avg);
            imwrite(uint16(Avg),outputpathAvgAll{item,1}{idx,1});
            tifwrite(uint16(imgReg),outputpathAll{item,1}{idx,1});
            shiftsAll{idx,1} = shiftsReg;
            imwrite(uint16(OriginalAvg(:,:,idx)),outputpathOriginalAvgAll{item,1}{idx,1});
        end
        
        % tif之间的校正
        zscale = 5;
        AvgAll2 = zeros(size(AvgAll,1),size(AvgAll,2),size(AvgAll,3)*zscale);
        num = 0;
        for i=1:size(AvgAll2,3)
            if mod(i,zscale)==1
                num = num+1;
                AvgAll2(:,:,i) = AvgAll(:,:,num);
            else
                AvgAll2(:,:,i) = AvgAll(:,:,num);
            end
        end
        options_nonrigid2 = NoRMCorreSetParms('d1',d1,'d2',d2,'grid_size',[grid_size1,grid_size2],'mot_uf',mot_uf,'bin_width',zscale-1,'max_shift',max_shift,'max_dev',max_dev,'us_fac',us_fac,'init_batch',1,'iter',iter);
%         options_rigid2 = NoRMCorreSetParms('d1',d1,'d2',d2,'bin_width',zscale-1,'max_shift',max_shift,'us_fac',us_fac,'init_batch',1,'iter',iter);
%         [AvgReg_00,shiftsReg2_00,~,~] = normcorre_batch3(AvgAll2,options_rigid2);
        [AvgReg_00,shiftsReg2_00,~,~] = normcorre_batch3(AvgAll2,options_nonrigid2);
        selectind = 1:zscale:size(AvgReg_00,3); selectind = selectind';
        AvgReg = [];shiftsReg2 = [];
        AvgReg = AvgReg_00(:,:,selectind);
        for i=1:size(selectind,1)
            shiftsReg2{i,1} = shiftsReg2_00(selectind(i,1),1).shifts;
        end
        d3 = 1;
        [xx_s,xx_f,yy_s,yy_f,~,~,~,~,~,~,~,~] = construct_grid(options_nonrigid2.grid_size,options_nonrigid2.mot_uf,d1,d2,d3,options_nonrigid2.min_patch_size);

        for idx = 1:size(outputpathAll{item,1},1)
            img = tifread(outputpathAll{item,1}{idx,1});
            fill_value = min(min(mean(img,3)));
            imgReg = zeros(size(img));
            % construct shifts matrix
            xshifts = zeros(size(AvgReg,1),size(AvgReg,2));
            yshifts = zeros(size(AvgReg,1),size(AvgReg,2));
            for i=1:length(xx_s)
                for j=1:length(yy_s)
                    xshifts(xx_s(i):xx_f(i),yy_s(j):yy_f(j))=shiftsReg2{idx,1}(i,j,1,1);
                    yshifts(xx_s(i):xx_f(i),yy_s(j):yy_f(j))=shiftsReg2{idx,1}(i,j,1,2);
                end
            end
            shifts_matrix = cat(3,-yshifts,-xshifts);
            for i=1:size(imgReg,3)
                I = double(img(:,:,i));
                IReg = imwarp(I,shifts_matrix,'FillValues',fill_value);
                imgReg(:,:,i) = IReg;
            end
            imgReg = double(imgReg);
            Avg = mean(imgReg,3);
            Max = max(imgReg,[],3);
            
            % save files
            imwrite(uint16(Avg),outputpathAvgAll{item,1}{idx,1});
            imwrite(uint16(Max),outputpathMaxAll{item,1}{idx,1});
            tifwrite(uint16(imgReg),outputpathAll{item,1}{idx,1});
            
            short_term_shifts = shiftsAll{idx,1};
            betweentif_shifts = shiftsReg2{idx,1};
            save(outputpathShiftsAll{item,1}{idx,1},'short_term_shifts','betweentif_shifts');
            
            img_back = imgaussfilt3(imgReg,50);
            mov_data_tmp = double(imgReg) - double(img_back);
            mov_data_tmp = imgaussfilt3(mov_data_tmp,1);
            imgReg = double(uint16(Rescale3D(mov_data_tmp,0,1).*max(max(max(imgReg)))));
            try
                Cor = double(correlation_image(imgReg));
                imwrite(Cor,outputpathCorAll{item,1}{idx,1});
            catch
                Cor = double(imgReg);
                imwrite(uint16(Cor),outputpathCorAll{item,1}{idx,1});
            end
            
            clear img imgReg
        end

        
        % generate Avg.tif
        outputpathvideotmp = outputpath{item,1};
        dirvideopath = dir([outputpathvideotmp,'/','*',opt.video.filetype]);
        videofoldername = dirvideopath(1).folder;
        nameCellvideo = Sortnat_Name(dirvideopath);
        SliceNum = zeros(size(nameCellvideo,1),1);
        for cont = 1:size(nameCellvideo,1)
            Info=imfinfo([videofoldername,'/',nameCellvideo{cont,1}]);
            SliceNum(cont,1) = size(Info,1);
        end
        SliceNum = double(SliceNum);
        outputpathtmp = [];
        outputpathtmp = outputpath{item,1}(1:end-length(opt.collection.processedvideo)-1);
        avgpath = [outputpathtmp,'/AvgAll'];
        diravgpath = dir([avgpath,'/','*',opt.video.filetype]);
        avgfoldername = diravgpath(1).folder;
        nameCellavg = Sortnat_Name(diravgpath);
        AvgAll = zeros(Height,Width); AvgAll = double(AvgAll);
        for cont = 1:size(nameCellavg,1)
            avgtmp = imread([avgfoldername,'/',nameCellavg{cont,1}]);
            avgtmp = double(avgtmp);
            AvgAll = AvgAll + (avgtmp - AvgAll)*(SliceNum(cont,1)/sum(SliceNum(1:cont,1)));
        end
        imwrite(uint16(AvgAll),[outputpathtmp,'/Avg','.',opt.video.filetype]);   
    end
    Template_Shifts1 = shiftsAll;
    Template_Shifts2 = shiftsReg2;
    
    %%其他通道数据处理
    for IND=1:size(other_item,1)
        item = other_item(IND);
        AvgAll = [];
        OriginalAvg = [];
        shiftsAll = [];
        for idx = 1:size(inputpathAll{item,1},1)
            tiffInfo = imfinfo(inputpathAll{item,1}{idx,1});
            options_nonrigid.tiffInfo = tiffInfo;
            options_nonrigid.inputpathAll = inputpathAll{item,1}{idx,1};
            options_nonrigid.OutputPath = inputpathAll{item,1}{idx,1};
            img = tifread(inputpathAll{item,1}{idx,1});
            img = double(img);
            if size(img,3)>1
                OriginalAvg(:,:,idx) = mean(img,3);
                fill_value = min(min(mean(img,3)));
                shiftsReg = Template_Shifts1{idx,1};
                [xx_s,xx_f,yy_s,yy_f,~,~,~,~,~,~,~,~] = construct_grid(options_nonrigid.grid_size,options_nonrigid.mot_uf,d1,d2,d3,options_nonrigid.min_patch_size);
                imgReg = zeros(size(img));
                xshifts = zeros(size(imgReg,1),size(imgReg,2));
                yshifts = zeros(size(imgReg,1),size(imgReg,2));
                for ii=1:size(imgReg,3)
                    for i=1:length(xx_s)
                        for j=1:length(yy_s)
                            xshifts(xx_s(i):xx_f(i),yy_s(j):yy_f(j))=shiftsReg(ii).shifts(i,j,1,1);
                            yshifts(xx_s(i):xx_f(i),yy_s(j):yy_f(j))=shiftsReg(ii).shifts(i,j,1,2);
                        end
                    end
                    shifts_matrix = cat(3,-yshifts,-xshifts);
                    I = double(img(:,:,ii));
                    IReg = imwarp(I,shifts_matrix,'FillValues',fill_value);
                    imgReg(:,:,ii) = IReg;
                end
                imgReg = double(imgReg);
                Avg = mean(imgReg,3);
            else
                OriginalAvg(:,:,idx) = img;
                imgReg = double(img);
                Avg = imgReg;
                shiftsReg = [];
            end
            AvgAll = cat(3,AvgAll,Avg);
            imwrite(uint16(Avg),outputpathAvgAll{item,1}{idx,1});
            tifwrite(uint16(imgReg),outputpathAll{item,1}{idx,1});
            shiftsAll{idx,1} = shiftsReg;
            imwrite(uint16(OriginalAvg(:,:,idx)),outputpathOriginalAvgAll{item,1}{idx,1});
        end
        % tif之间的校正
        shiftsReg2 = Template_Shifts2;
        [xx_s,xx_f,yy_s,yy_f,~,~,~,~,~,~,~,~] = construct_grid(options_nonrigid2.grid_size,options_nonrigid2.mot_uf,d1,d2,d3,options_nonrigid2.min_patch_size);
        % tif间校正
        for idx = 1:size(outputpathAll{item,1},1)
            img = tifread(outputpathAll{item,1}{idx,1});
            fill_value = min(min(mean(img,3)));
            imgReg = zeros(size(img));
            % construct shifts matrix
            xshifts = zeros(size(AvgReg,1),size(AvgReg,2));
            yshifts = zeros(size(AvgReg,1),size(AvgReg,2));
            for i=1:length(xx_s)
                for j=1:length(yy_s)
                    xshifts(xx_s(i):xx_f(i),yy_s(j):yy_f(j))=shiftsReg2{idx,1}(i,j,1,1);
                    yshifts(xx_s(i):xx_f(i),yy_s(j):yy_f(j))=shiftsReg2{idx,1}(i,j,1,2);
                end
            end
            shifts_matrix = cat(3,-yshifts,-xshifts);
            for i=1:size(imgReg,3)
                I = double(img(:,:,i));
                IReg = imwarp(I,shifts_matrix,'FillValues',fill_value);
                imgReg(:,:,i) = IReg;
            end
            imgReg = double(imgReg);
            Avg = mean(imgReg,3);
            Max = max(imgReg,[],3);
            
            % save files
            imwrite(uint16(Avg),outputpathAvgAll{item,1}{idx,1});
            imwrite(uint16(Max),outputpathMaxAll{item,1}{idx,1});
            tifwrite(uint16(imgReg),outputpathAll{item,1}{idx,1});
            
            short_term_shifts = shiftsAll{idx,1};
            betweentif_shifts = shiftsReg2{idx,1};
            save(outputpathShiftsAll{item,1}{idx,1},'short_term_shifts','betweentif_shifts');
            
            img_back = imgaussfilt3(imgReg,50);
            mov_data_tmp = double(imgReg) - double(img_back);
            mov_data_tmp = imgaussfilt3(mov_data_tmp,1);
            imgReg = double(uint16(Rescale3D(mov_data_tmp,0,1).*max(max(max(imgReg)))));
            try
                Cor = double(correlation_image(imgReg));
                imwrite(Cor,outputpathCorAll{item,1}{idx,1});
            catch
                Cor = double(imgReg);
                imwrite(uint16(Cor),outputpathCorAll{item,1}{idx,1});
            end
            
            clear img imgReg
        end
        
        % generate Avg.tif
        outputpathvideotmp = outputpath{item,1};
        dirvideopath = dir([outputpathvideotmp,'/','*',opt.video.filetype]);
        videofoldername = dirvideopath(1).folder;
        nameCellvideo = Sortnat_Name(dirvideopath);
        SliceNum = zeros(size(nameCellvideo,1),1);
        for cont = 1:size(nameCellvideo,1)
            Info=imfinfo([videofoldername,'/',nameCellvideo{cont,1}]);
            SliceNum(cont,1) = size(Info,1);
        end
        SliceNum = double(SliceNum);
        outputpathtmp = [];
        outputpathtmp = outputpath{item,1}(1:end-length(opt.collection.processedvideo)-1);
        avgpath = [outputpathtmp,'/AvgAll'];
        diravgpath = dir([avgpath,'/','*',opt.video.filetype]);
        avgfoldername = diravgpath(1).folder;
        nameCellavg = Sortnat_Name(diravgpath);
        AvgAll = zeros(Height,Width); AvgAll = double(AvgAll);
        for cont = 1:size(nameCellavg,1)
            avgtmp = imread([avgfoldername,'/',nameCellavg{cont,1}]);
            avgtmp = double(avgtmp);
            AvgAll = AvgAll + (avgtmp - AvgAll)*(SliceNum(cont,1)/sum(SliceNum(1:cont,1)));
        end
        imwrite(uint16(AvgAll),[outputpathtmp,'/Avg','.',opt.video.filetype]);
    end
else
    disp('Nonrigid is not available now');
end
end


